import { useState, useRef, useCallback, useEffect } from "react";

export function useGeminiLive({ backendUrl = "ws://localhost:8080/ws" } = {}) {
  const [isConnected, setIsConnected] = useState(false);
  const [isListening, setIsListening] = useState(false);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [productScreen, setProductScreen] = useState(null);
  const [orders, setOrders] = useState([]);
  const [error, setError] = useState(null);
  const [statusText, setStatusText] = useState("Tap to start");

  const wsRef = useRef(null);
  const audioContextRef = useRef(null);
  const mediaStreamRef = useRef(null);
  const processorRef = useRef(null);
  const playbackQueueRef = useRef([]);
  const isPlayingRef = useRef(false);
  const nextStartTimeRef = useRef(0);
  const processingTimeoutRef = useRef(null);

  const clearProcessing = useCallback(() => {
    setIsProcessing(false);
    if (processingTimeoutRef.current) {
      clearTimeout(processingTimeoutRef.current);
      processingTimeoutRef.current = null;
    }
  }, []);

  const startProcessing = useCallback(() => {
    setIsProcessing(true);
    setStatusText("Thinking...");
    if (processingTimeoutRef.current) clearTimeout(processingTimeoutRef.current);
    processingTimeoutRef.current = setTimeout(() => setIsProcessing(false), 90000);
  }, []);

  const playNextInQueue = useCallback(() => {
    if (isPlayingRef.current || playbackQueueRef.current.length === 0) return;
    isPlayingRef.current = true;
    setIsSpeaking(true);
    setStatusText("Speaking...");
    const { buffer } = playbackQueueRef.current.shift();
    const ctx = audioContextRef.current;
    if (!ctx) { isPlayingRef.current = false; return; }
    const source = ctx.createBufferSource();
    source.buffer = buffer;
    source.connect(ctx.destination);
    const now = ctx.currentTime;
    const startTime = Math.max(now, nextStartTimeRef.current);
    source.start(startTime);
    nextStartTimeRef.current = startTime + buffer.duration;
    source.onended = () => {
      isPlayingRef.current = false;
      if (playbackQueueRef.current.length === 0) {
        setIsSpeaking(false);
        setStatusText("Listening...");
      } else playNextInQueue();
    };
  }, []);

  const playAudioChunk = useCallback((base64Data, sampleRate = 24000) => {
    try {
      clearProcessing();
      const binary = atob(base64Data);
      const bytes = new Uint8Array(binary.length);
      for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);
      const int16 = new Int16Array(bytes.buffer);
      const float32 = new Float32Array(int16.length);
      for (let i = 0; i < int16.length; i++) float32[i] = int16[i] / 32768.0;
      const ctx = audioContextRef.current;
      if (!ctx) return;
      const audioBuffer = ctx.createBuffer(1, float32.length, sampleRate);
      audioBuffer.getChannelData(0).set(float32);
      playbackQueueRef.current.push({ buffer: audioBuffer });
      playNextInQueue();
    } catch (e) { console.error("Playback error", e); }
  }, [playNextInQueue, clearProcessing]);

  const startMic = useCallback(async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true }
      });
      mediaStreamRef.current = stream;
      const ctx = new (window.AudioContext || window.webkitAudioContext)();
      audioContextRef.current = ctx;
      if (ctx.state === "suspended") await ctx.resume();
      const source = ctx.createMediaStreamSource(stream);
      const processor = ctx.createScriptProcessor(2048, 1, 1);
      processorRef.current = processor;
      const targetRate = 16000;
      const ratio = ctx.sampleRate / targetRate;
      processor.onaudioprocess = (e) => {
        if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) return;
        const input = e.inputBuffer.getChannelData(0);
        let energy = 0;
        for (let i = 0; i < input.length; i++) energy += input[i] * input[i];
        energy /= input.length;
        if (energy > 0.008 && !isProcessing) startProcessing();
        const outLength = Math.floor(input.length / ratio);
        const int16 = new Int16Array(outLength);
        for (let i = 0; i < outLength; i++) {
          const s = Math.max(-1, Math.min(1, input[Math.floor(i * ratio)] || 0));
          int16[i] = s < 0 ? s * 0x8000 : s * 0x7FFF;
        }
        const u8 = new Uint8Array(int16.buffer);
        let binary = "";
        for (let i = 0; i < u8.length; i++) binary += String.fromCharCode(u8[i]);
        wsRef.current.send(JSON.stringify({ type: "audio", data: btoa(binary) }));
      };
      source.connect(processor);
      processor.connect(ctx.destination);
      setIsListening(true);
      setStatusText("Listening...");
    } catch (e) {
      setError("Microphone permission denied");
    }
  }, [isProcessing, startProcessing]);

  const stopMic = useCallback(() => {
    if (processorRef.current) { processorRef.current.disconnect(); processorRef.current = null; }
    if (mediaStreamRef.current) { mediaStreamRef.current.getTracks().forEach(t => t.stop()); mediaStreamRef.current = null; }
    setIsListening(false);
  }, []);

  const connect = useCallback(async () => {
    setError(null);
    const ws = new WebSocket(backendUrl);
    wsRef.current = ws;
    ws.onopen = () => { setIsConnected(true); startMic(); };
    ws.onmessage = (event) => {
      const msg = JSON.parse(event.data);
      if (msg.type === "audio") playAudioChunk(msg.data, msg.sample_rate || 24000);
      else if (msg.type === "tool_result") {
        if (msg.name === "reserve_product" && msg.result?.success && msg.result.reservation) {
          setOrders(prev => {
            const exists = prev.some(o => o.reference === msg.result.reservation.reference);
            return exists ? prev : [...prev, msg.result.reservation];
          });
        }
        startProcessing();
      }
      else if (msg.type === "show_products") {
        setProductScreen({ category: msg.category, products: msg.products });
        clearProcessing();
        setStatusText("Here are the products");
      }
      else if (msg.type === "close_session") {
        disconnect();
      }
      else if (msg.type === "error") {
        setError(msg.message);
        clearProcessing();
      }
    };
    ws.onclose = () => { setIsConnected(false); stopMic(); clearProcessing(); setStatusText("Session ended"); };
    ws.onerror = () => setError("Connection failed");
  }, [backendUrl, startMic, stopMic, playAudioChunk, startProcessing, clearProcessing]);

  const disconnect = useCallback(() => {
    if (wsRef.current) { try { wsRef.current.send(JSON.stringify({ type: "close" })); } catch {} wsRef.current.close(); }
    stopMic();
    setIsConnected(false);
    playbackQueueRef.current = [];
    isPlayingRef.current = false;
    nextStartTimeRef.current = 0;
    setProductScreen(null);
    setStatusText("Tap to start");
    clearProcessing();
  }, [stopMic, clearProcessing]);

  useEffect(() => { return () => { disconnect(); if (processingTimeoutRef.current) clearTimeout(processingTimeoutRef.current); }; }, [disconnect]);

  return { isConnected, isListening, isSpeaking, isProcessing, productScreen, orders, error, statusText, connect, disconnect };
}
