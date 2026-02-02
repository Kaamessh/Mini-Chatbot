import React, { useState, useEffect } from "react";
import ChatWindow from "./components/ChatWindow";
import MessageInput from "./components/MessageInput";
import Sidebar from "./components/Sidebar";
import HeaderGreeting from "./components/HeaderGreeting";
import DashboardCards from "./components/DashboardCards";

export default function App() {
  const [messages, setMessages] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem("chat_history") || "[]");
    } catch {
      return [];
    }
  });
  const [dark, setDark] = useState(true);
  const [greeting, setGreeting] = useState("");
  const [chatId, setChatId] = useState(() => {
    try {
      return localStorage.getItem("current_chat_id") || "";
    } catch {
      return "";
    }
  });
  const [chats, setChats] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem("chats_index") || "[]");
    } catch {
      return [];
    }
  });

  useEffect(() => {
    localStorage.setItem(`chat_${chatId}`, JSON.stringify(messages));
  }, [messages, chatId]);

  useEffect(() => {
    localStorage.setItem("current_chat_id", chatId);
  }, [chatId]);

  useEffect(() => {
    localStorage.setItem("chats_index", JSON.stringify(chats));
  }, [chats]);

  // Normalize legacy chats_index formats (strings) into objects {id,title}
  useEffect(() => {
    try {
      const meta = JSON.parse(localStorage.getItem("chat_meta") || "{}");
      const normalized = (Array.isArray(chats) ? chats : []).map((c) => {
        if (typeof c === "string") {
          const id = c;
          const title = (meta[id] && meta[id].title) ? meta[id].title : id.replace("chat_", "New Chat ");
          return { id, title };
        }
        return c;
      });
      // If any item was a string, update state and storage
      if (normalized.some((c, i) => typeof chats[i] === "string")) {
        setChats(normalized);
        localStorage.setItem("chats_index", JSON.stringify(normalized));
      }
    } catch {}
  }, []);

  useEffect(() => {
    // fetch greeting for header
    (async () => {
      try {
        const resp = await fetch("/api/greeting");
        if (resp.ok) {
          const data = await resp.json();
          setGreeting(data.greeting || "Good Evening");
        }
      } catch {}
    })();
  }, []);

  const sendMessage = async (text) => {
    if (!text) return;
    // add user msg
    const userMsg = { id: Date.now() + "_u", role: "user", text };
    setMessages((m) => [...m, userMsg]);

    // add a typing placeholder for assistant
    const placeholder = { id: Date.now() + "_t", role: "assistant", text: "⏳ typing..." };
    setMessages((m) => [...m, placeholder]);

    try {
      // call backend (use /api/chat if proxy; otherwise full URL)
      const resp = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text }),
      });

      if (!resp.ok) throw new Error(`Status ${resp.status}`);
      const data = await resp.json();
      const answer = data.response || "No response";

      // replace placeholder with real assistant message
      setMessages((m) => {
        const withoutPlaceholder = m.filter((x) => x.id !== placeholder.id);
        return [...withoutPlaceholder, { id: Date.now() + "_a", role: "assistant", text: answer }];
      });
    } catch (err) {
      setMessages((m) => {
        const withoutPlaceholder = m.filter((x) => x.id !== placeholder.id);
        return [...withoutPlaceholder, { id: Date.now() + "_a", role: "assistant", text: "Error: " + err.message }];
      });
    }

    // If this is the first message in a "New Chat", rename the chat using first 16 characters (including spaces)
    try {
      const meta = JSON.parse(localStorage.getItem("chat_meta") || "{}");
      const current = meta[chatId];
      if (current && current.title === "New Chat") {
        const normalized = text.trim();
        const title = normalized.length > 16 ? normalized.slice(0, 16) : normalized;
        meta[chatId] = { ...current, title: title || "New Chat" };
        localStorage.setItem("chat_meta", JSON.stringify(meta));
        setChats((list) => list.map((c) => (c.id === chatId ? { ...c, title: meta[chatId].title } : c)));
      }
    } catch {}
  };

  // Chat session actions
  const newChat = () => {
    const id = `chat_${Date.now()}`;
    const meta = JSON.parse(localStorage.getItem("chat_meta") || "{}");
    meta[id] = { title: "New Chat" };
    localStorage.setItem("chat_meta", JSON.stringify(meta));
    setChats((list) => [{ id, title: "New Chat" }, ...list]);
    setChatId(id);
    setMessages([]);
  };

  const loadChat = (id) => {
    setChatId(id);
    try {
      const stored = JSON.parse(localStorage.getItem(`chat_${id}`) || "[]");
      setMessages(stored);
    } catch {
      setMessages([]);
    }
    // ensure active chat reflects in list immediately
    setChats((list) => list.map((c) => (typeof c === "string" ? { id: c, title: c } : c)));
  };

  const renameChat = (id, newTitle) => {
    if (!id) return;
    const title = (newTitle || "").trim();
    const meta = JSON.parse(localStorage.getItem("chat_meta") || "{}");
    if (!meta[id]) meta[id] = {};
    meta[id].title = title || meta[id].title || "New Chat";
    localStorage.setItem("chat_meta", JSON.stringify(meta));
    setChats((list) => list.map((c) => (c.id === id ? { ...c, title: meta[id].title } : c)));
  };

  const deleteChat = (id) => {
    if (!id) return;
    try {
      localStorage.removeItem(`chat_${id}`);
      const meta = JSON.parse(localStorage.getItem("chat_meta") || "{}");
      if (meta[id]) {
        delete meta[id];
        localStorage.setItem("chat_meta", JSON.stringify(meta));
      }
    } catch {}
    setChats((list) => list.filter((c) => c.id !== id));
    // If deleting current chat, switch to the most recent remaining chat or start a new one
    setChatId((curr) => {
      if (curr !== id) return curr;
      const next = (prev => {
        const updated = (Array.isArray(chats) ? chats.filter((c) => c.id !== id) : []);
        return updated.length ? updated[0].id : "";
      })();
      if (next) {
        // load next chat messages
        try {
          const stored = JSON.parse(localStorage.getItem(`chat_${next}`) || "[]");
          setMessages(stored);
        } catch { setMessages([]); }
        return next;
      }
      // No chats left, create a fresh one
      const newId = `chat_${Date.now()}`;
      const meta2 = JSON.parse(localStorage.getItem("chat_meta") || "{}");
      meta2[newId] = { title: "New Chat" };
      localStorage.setItem("chat_meta", JSON.stringify(meta2));
      setChats([{ id: newId, title: "New Chat" }]);
      setMessages([]);
      return newId;
    });
  };

  return (
    <div className={dark ? "app dark" : "app"}>
      <Sidebar
        chats={chats}
        currentChatId={chatId}
        onNewChat={newChat}
        onSelectChat={loadChat}
        onRenameChat={renameChat}
        onDeleteChat={deleteChat}
        onClear={() => {
          // Clear only current chat
          localStorage.removeItem(`chat_${chatId}`);
          setMessages([]);
        }}
      />

      <div className="content">
        <HeaderGreeting greeting={greeting} />

        <div className="composer">
          <MessageInput onSend={sendMessage} />
          <div className="quick-actions">
            <button className="ghost" title="Attach">📎</button>
            <button className="pill" onClick={() => alert("Image generation is coming soon")}>Create an image</button>
            <button className="pill" onClick={() => alert("Web search is coming soon")}>Search the web</button>
            <button className="ghost" title="Voice">🎤</button>
          </div>
        </div>

        <ChatWindow messages={messages} />
        <DashboardCards />
      </div>
    </div>
  );
}
