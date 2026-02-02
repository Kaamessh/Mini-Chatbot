import React from "react";

export default function ChatBubble({ role, text }) {
  const isUser = role === "user";
  return (
    <div className={`bubble ${isUser ? "user" : "assistant"}`}>
      <div className="bubble-inner">
        <div className="meta">{isUser ? "You" : "Assistant"}</div>
        <pre className="text">{text}</pre>
      </div>
    </div>
  );
}
