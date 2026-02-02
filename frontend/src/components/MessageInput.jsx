import React, { useState } from "react";

export default function MessageInput({ onSend }) {
  const [v, setV] = useState("");
  const submit = () => {
    if (!v.trim()) return;
    onSend(v.trim());
    setV("");
  };
  return (
    <div className="input-row">
      <input
        type="text"
        placeholder="Type your message and press Enter..."
        value={v}
        onChange={(e) => setV(e.target.value)}
        onKeyDown={(e) => { if (e.key === "Enter") submit(); }}
      />
      <button onClick={submit}>Send</button>
    </div>
  );
}
