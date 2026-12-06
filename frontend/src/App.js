import React, { useState, useRef, useEffect } from "react";
import { useGeminiLive } from "./useGeminiLive";
import "./App.css";

function App() {
  const {
    isConnected, isListening, isSpeaking, transcripts, toolResults, error,
    connect, disconnect, sendText, productScreen, isProcessing, orders,
  } = useGeminiLive({ backendUrl: process.env.REACT_APP_BACKEND_WS || "ws://localhost:8080/ws" });

  const [input, setInput] = useState("");
  const messagesEndRef = useRef(null);

  // Auto-scroll to latest message
  useEffect(() => {
    if (messagesEndRef.current) {
      messagesEndRef.current.scrollIntoView({ behavior: "smooth" });
    }
  }, [transcripts]);

  const handleSend = () => {
    if (input.trim() && isConnected) {
      sendText(input.trim());
      setInput("");
    }
  };

  return (
    <div className="app">
      <header>
        <h1>VoxCart</h1>
        <p>Smart In-Store Voice Shopping Assistant</p>
        <p className="subtitle">English • Hindi • Kannada</p>
      </header>

      <main>
        <div className="controls">
          {!isConnected ? (
            <button className="btn primary" onClick={connect}>Start Voice Session</button>
          ) : (
            <button className="btn danger" onClick={disconnect}>End Session</button>
          )}
          <div className="status">
            <span className={isConnected ? "on" : "off"}>●</span>
            {isConnected ? (isListening ? "Listening..." : "Connected") : "Disconnected"}
            {isSpeaking && " • Speaking"}
          </div>
        </div>

        {isListening && !isSpeaking && (
          <div className="listening-indicator">
            <div className="wave"></div>
            <div className="wave"></div>
            <div className="wave"></div>
            <span>Listening…</span>
          </div>
        )}

        {isProcessing && (
          <div className="processing">
            <div className="spinner"></div>
            <span>Processing your request… please wait</span>
          </div>
        )}

        {error && <div className="error">{error}</div>}

        {orders && orders.length > 0 && (
          <div className="orders-section">
            <h3>Your Reservations</h3>
            {orders.map((o, idx) => (
              <div key={idx} className="order-card">
                <p><strong>Reference:</strong> {o.reference}</p>
                <p><strong>Product:</strong> {o.product_name}</p>
                <p><strong>Customer:</strong> {o.customer_name}</p>
                <p><strong>Status:</strong> {o.status} ({o.expires_in})</p>
              </div>
            ))}
          </div>
        )}

        {productScreen && productScreen.products && productScreen.products.length > 0 && (
          <div className="product-screen">
            <h3>Showing: {productScreen.category || "Products"}</h3>
            <div className="product-grid">
              {productScreen.products.map((p) => (
                <div key={p.id} className="product-card">
                  <div className="product-img">
                    {p.image ? <img src={p.image} alt={p.name} /> : <div className="placeholder-img">{p.category}</div>}
                  </div>
                  <div className="product-info">
                    <strong>{p.name}</strong>
                    <div className="price">₹{p.price?.toLocaleString()}</div>
                    <div className="desc">{p.description}</div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        <div className="transcript">
          <h3>Conversation</h3>
          <div className="messages">
            {transcripts.length === 0 && <p className="placeholder">Waiting for messages...</p>}
            {transcripts.map(t => (
              <div key={t.id} className={`msg ${t.role}`}>
                <strong>{t.role === "user" ? "You" : "VoxCart"}:</strong> {t.text}
              </div>
            ))}
            <div ref={messagesEndRef} />
          </div>
        </div>

        <div className="tools">
          <h3>Results</h3>
          {toolResults.length === 0 && <p className="placeholder">Search results will appear here</p>}
          {toolResults.map(tr => (
            <div key={tr.id} className="tool-summary">
              <strong>{tr.name.replace(/_/g, " ")}</strong>
              {tr.name === "search_products" && tr.result?.products && (
                <ul>
                  {tr.result.products.map(p => (
                    <li key={p.id}>{p.name} — ₹{p.price?.toLocaleString()}</li>
                  ))}
                </ul>
              )}
              {tr.name === "reserve_product" && tr.result?.success && (
                <p>Reserved: {tr.result.reservation?.product_name} (Ref: {tr.result.reservation?.reference})</p>
              )}
              {tr.name === "check_store_inventory" && (
                <p>Stock: {tr.result?.quantity} at {tr.result?.branch_id}</p>
              )}
              {tr.name === "get_product_location" && (
                <p>Location: {tr.result?.location}</p>
              )}
            </div>
          ))}
        </div>

        <div className="text-fallback">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && handleSend()}
            placeholder={isConnected ? "Type and press Enter..." : "Start a session first"}
            disabled={!isConnected}
          />
          <button className="btn primary" onClick={handleSend} disabled={!isConnected || !input.trim()} style={{marginLeft:8}}>
            Send
          </button>
        </div>
      </main>
    </div>
  );
}

export default App;
