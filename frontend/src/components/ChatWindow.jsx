import React, { useRef, useEffect } from "react";
import ChatBubble from "./ChatBubble";

export default function ChatWindow({ messages = [] }) {
  const sc = useRef();
  useEffect(() => {
    sc.current?.scrollTo({ top: sc.current.scrollHeight, behavior: "smooth" });
  }, [messages]);

  return (
    <div className="chat-window" ref={sc}>
      {messages.length === 0 && <div className="hint">Say hello — try “Explain reinforcement learning”.</div>}
      {messages.map((m) => <ChatBubble key={m.id} role={m.role} text={m.text} />)}
    </div>
  );
}

