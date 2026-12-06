import React, { useState, useEffect } from "react";
import { useGeminiLive } from "./useGeminiLive";
import "./App.css";

function App() {
  const [showSplash, setShowSplash] = useState(true);

  useEffect(() => {
    const timer = setTimeout(() => setShowSplash(false), 9500);
    return () => clearTimeout(timer);
  }, []);

  const {
    isConnected, isListening, isSpeaking, isProcessing,
    productScreen, orders, error, statusText, connect, disconnect
  } = useGeminiLive({ backendUrl: process.env.REACT_APP_BACKEND_WS || "ws://localhost:8080/ws" });

  if (showSplash) {
    return (
      <div className="phone">
        <div className="splash">
          <div className="qr-frame">
            <div className="qr-code">
              <div className="qr-corner tl"></div>
              <div className="qr-corner tr"></div>
              <div className="qr-corner bl"></div>
              <div className="qr-corner br"></div>
              <div className="scan-line"></div>
              <div className="qr-text">VOXCART</div>
            </div>
          </div>
          <p className="splash-text">Scanning QR code…</p>
          <p className="splash-sub">Opening in-store assistant</p>
        </div>
      </div>
    );
  }

  return (
    <div className="phone">
      <div className="phone-header">
        <div className="notch"></div>
        <h1>VoxCart</h1>
        <p>In-Store Voice Assistant</p>
      </div>

      <div className="phone-body">
        <div className={`orb ${isListening ? "listening" : ""} ${isSpeaking ? "speaking" : ""}`}>
          <div className="orb-inner">AI</div>
        </div>
        <div className="status-text">{statusText}</div>

        {error && <div className="error">{error}</div>}

        {orders.length > 0 && (
          <div className="section">
            <h3>Your Reservations</h3>
            {orders.map((o, i) => (
              <div key={i} className="order-card">
                <strong>{o.product_name}</strong>
                <div>Ref: {o.reference}</div>
                <div>{o.customer_name} • {o.expires_in}</div>
              </div>
            ))}
          </div>
        )}

        {productScreen?.products?.length > 0 && (
          <div className="section">
            <h3>{productScreen.category || "Products"}</h3>
            <div className="product-list">
              {productScreen.products.map(p => (
                <div key={p.id} className="product-card">
                  {p.image && <img src={p.image} alt={p.name} />}
                  <div>
                    <strong>{p.name}</strong>
                    <div className="price">₹{p.price?.toLocaleString()}</div>
                    <div className="desc">{p.description}</div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        <div className="action">
          {!isConnected ? (
            <button className="btn start" onClick={connect}>Start Voice</button>
          ) : (
            <button className="btn end" onClick={disconnect}>End Session</button>
          )}
        </div>
      </div>
    </div>
  );
}

export default App;
