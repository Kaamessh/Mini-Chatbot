import React, { useMemo, useState } from "react";

export default function Sidebar({ chats = [], currentChatId, onNewChat, onSelectChat, onRenameChat, onDeleteChat, onClear }) {
  const [q, setQ] = useState("");
  const [editingId, setEditingId] = useState("");
  const [editValue, setEditValue] = useState("");
  const [openMenuId, setOpenMenuId] = useState("");
  const filtered = useMemo(() => {
    if (!q) return chats;
    return chats.filter((c) => (c.title || c.id).toLowerCase().includes(q.toLowerCase()));
  }, [q, chats]);

  return (
    <aside className="sidebar">
      <div className="sidebar-header">
        <input
          className="search"
          placeholder="Search chats"
          value={q}
          onChange={(e) => setQ(e.target.value)}
        />
      </div>

      <div className="chat-actions">
        <button className="pill" onClick={onNewChat}>New Chat</button>
      </div>

      <div className="chat-history">
        <div className="section-title">Chat History</div>
        <div className="history-list">
          {filtered.length === 0 && <div className="section-item">No chats found</div>}
          {filtered.map(({ id, title }) => (
            <div key={id} className={"history-item row" + (id === currentChatId ? " active" : "")}>
              {editingId === id ? (
                <input
                  className="history-edit"
                  value={editValue}
                  autoFocus
                  onChange={(e) => setEditValue(e.target.value)}
                  onBlur={() => { onRenameChat(id, editValue); setEditingId(""); }}
                  onKeyDown={(e) => {
                    if (e.key === "Enter") { onRenameChat(id, editValue); setEditingId(""); }
                    if (e.key === "Escape") { setEditingId(""); }
                  }}
                />
              ) : (
                <button className="history-btn" onClick={() => onSelectChat(id)} title={title || id}>
                  {title || id}
                </button>
              )}
              <button
                className="history-menu"
                title="Rename"
                onClick={() => setOpenMenuId(openMenuId === id ? "" : id)}
              >
                ⋯
              </button>
              {openMenuId === id && (
                <div className="history-dropdown">
                  <button className="dropdown-item" onClick={() => { setEditingId(id); setEditValue(title || id); setOpenMenuId(""); }}>
                    Change name
                  </button>
                  <button className="dropdown-item danger" onClick={() => { setOpenMenuId(""); onDeleteChat(id); }}>
                    Delete chat
                  </button>
                </div>
              )}
            </div>
          ))}
        </div>
      </div>

      <div className="sidebar-footer">
        <button className="pill" onClick={onClear}>Clear History</button>
      </div>
    </aside>
  );
}
