import React, { useState, useRef, useEffect } from "react";
import axios from "axios";
import "./index.css";
import "./modal.css";
import PHQ9 from "./PHQ9";
import GAD7 from "./GAD7";
import CBTModule from "./CBTModule";
import { API_BASE_URL } from "./api";
import { User, Bot, Brain, ClipboardList, Frown, Smile, Activity } from "lucide-react";


function App() {
  const USER_ID = "user123";
  const [message, setMessage] = useState("");
  const [chat, setChat] = useState([]);
  const [showPHQ9, setShowPHQ9] = useState(false);
  const [showGAD7, setShowGAD7] = useState(false);
  const [cbtModule, setCbtModule] = useState(null);
  const chatEndRef = useRef(null);
  // Show student-focused welcome message when chat loads
  useEffect(() => {
    setChat([
      {
        user: "Bot",
        text: "👋 Hey there! I’m your Student Wellness Assistant. How are you feeling today? You can talk to me about exam stress, anxiety, or anything on your mind — I’m here to listen.",
        emotion: "neutral"
      }
    ]);
  }, []);

  // Auto-scroll on new message
  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [chat]);

  const addMessage = (msgObj) => setChat((prev) => [...prev, msgObj]);

  // -----------------------------
  // Main sendMessage handler
  // -----------------------------
  const sendMessage = async () => {
    if (!message.trim()) return;

    addMessage({ user: "You", text: message });
    const userMsg = message;
    setMessage("");

    try {
      const res = await axios.post(`${API_BASE_URL}/chat`, {
        user_id: USER_ID,
        message: userMsg,
      });

      const botText = res.data.reply;
      const meta = res.data.meta || {};
      const emotion = meta.emotion || null;

      // 🧠 Add bot message + emotion + meta info
      addMessage({
        user: "Bot",
        text: botText,
        emotion: emotion,
        meta: meta, // ✅ include this
      });

      // --- Handle CBT triggers ---
      if (meta.trigger === "cbt_breathing" || meta.suggest === "cbt_breathing") {
        addMessage({
          user: "Bot",
          text: "🫁 Let's try a short Box Breathing exercise to relax before your next study session.",
        });
        setCbtModule("breathing");
      } else if (meta.trigger === "cbt_behavioral" || meta.suggest === "cbt_behavioral") {
        addMessage({
          user: "Bot",
          text: "🌞 Let's try a Behavioral Activation exercise — maybe a small enjoyable activity after studying?",
        });
        setCbtModule("behavioral_activation");
      } else if (meta.trigger === "cbt_cognitive" || meta.suggest === "cbt_cognitive") {
        addMessage({
          user: "Bot",
          text: "💭 Let's try a Cognitive Restructuring exercise — helpful if you're feeling low about marks or exams.",
        });
        setCbtModule("cognitive_restructuring");
      }
    } catch (err) {
      addMessage({
        user: "Bot",
        text: "Oops! Something went wrong connecting to the server.",
      });
    }
  };

  // -----------------------------
  // JSX rendering
  // -----------------------------
  return (
    <div className="chat-app">
      {/* Header */}
      <div className="chat-header">
        <h2 className="chat-title">
          <Brain size={22} strokeWidth={1.5} style={{ marginRight: "8px" }} />
          Mental Wellness Assistant
        </h2>
        <p>Talk to me about your stress, anxiety, or mood.</p>
      </div>

      {/* Chat messages */}
      <div className="chat-body">
        {chat.length === 0 ? (
          <div
            style={{
              textAlign: "center",
              color: "#444",
              marginTop: "100px",
              display: "flex",
              flexDirection: "column",
              alignItems: "center",
              justifyContent: "center",
              padding: "0 20px",
            }}
          >
            <Brain size={48} strokeWidth={1.5} />
            <h3 style={{ marginTop: "15px", fontSize: "1.2rem", fontWeight: "600" }}>
              Hey student 👋
            </h3>
            <p
              style={{
                fontSize: "0.95rem",
                color: "#555",
                marginTop: "8px",
                lineHeight: "1.5",
                maxWidth: "320px",
              }}
            >
              I’m your <strong>Student Wellness Assistant</strong>.
              Feeling anxious about exams, overwhelmed with assignments,
              or just not okay lately?
              Let’s talk — I’m here to help you manage your stress and emotions 💬
            </p>
          </div>
        ) : (
          chat.map((c, i) => (
            <div
              key={i}
              className={`chat-message ${c.user === "You" ? "user" : "bot"}`}
            >
              <div className="avatar">
                {c.user === "You" ? <User size={28} /> : <Bot size={28} />}
              </div>
              <div className="message-text">
                {c.text}

                {/* 🧠 Emotion label */}
                {c.emotion && (
                  <p
                    style={{
                      fontSize: "0.8em",
                      color: "#666",
                      marginTop: "4px",
                      display: "flex",
                      alignItems: "center",
                      gap: "4px",
                      fontStyle: "italic",
                    }}
                  >
                    <Brain size={14} strokeWidth={1.5} />
                    <span>
                      Detected emotion: <strong>{c.emotion}</strong>
                    </span>
                  </p>
                )}

                {/* 🚨 Crisis Alert Display */}
                {c.meta?.crisis && (
                  <div
                    style={{
                      background: "#ffe6e6",
                      border: "1px solid #ff9999",
                      color: "#b30000",
                      padding: "10px",
                      borderRadius: "8px",
                      marginTop: "8px",
                      fontSize: "0.9em",
                      lineHeight: "1.4",
                    }}
                  >
                    🚨 <strong>Crisis Detected</strong>:
                    Please reach out to someone you trust or contact the following helplines:
                    <br />
                    📞 <strong>KIRAN Helpline (India):</strong> 9152987821
                    <br />
                    💬 <strong>AASRA:</strong> 91-9820466726
                    <br />
                    You’re not alone — help is available.
                  </div>
                )}

                {/* ⚠️ Crisis Warning (early signs) */}
                {c.meta?.crisis_warning && (
                  <div
                    style={{
                      background: "#fff3cd",
                      border: "1px solid #ffeeba",
                      color: "#856404",
                      padding: "10px",
                      borderRadius: "8px",
                      marginTop: "8px",
                      fontSize: "0.9em",
                      lineHeight: "1.4",
                    }}
                  >
                    ⚠️ <strong>Emotional Distress Detected:</strong>
                    It sounds like you’re going through a tough time.
                    Would you like to try a short grounding or breathing exercise to help you feel calmer?
                  </div>
                )}


                {/* contextual quick actions for bot messages */}
                {c.user === "Bot" && (
                  <div style={{ marginTop: 8 }}>
                    {c.text.toLowerCase().includes("phq-9") && (
                      <button onClick={() => setShowPHQ9(true)}>Take PHQ-9</button>
                    )}
                    {c.text.toLowerCase().includes("gad-7") && (
                      <button onClick={() => setShowGAD7(true)}>Take GAD-7</button>
                    )}
                    {c.text.toLowerCase().includes("cbt") && (
                      <button onClick={() => setCbtModule("breathing")}>
                        Try CBT
                      </button>
                    )}
                  </div>
                )}
              </div>
            </div>
          ))
        )}
        <div ref={chatEndRef}></div>
      </div>


      {/* Footer */}
      <div className="chat-footer">
        <input
          type="text"
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          placeholder="Type a message..."
          onKeyDown={(e) => e.key === "Enter" && sendMessage()}
        />
        <button onClick={sendMessage}>Send</button>
      </div>

      {/* --- Modals / Components --- */}
      {showPHQ9 && <PHQ9 onClose={() => setShowPHQ9(false)} />}
      {showGAD7 && <GAD7 onClose={() => setShowGAD7(false)} />}
      {cbtModule && (
        <CBTModule moduleName={cbtModule} onClose={() => setCbtModule(null)} />
      )}
    </div>
  );
}

export default App;
