import React from "react";

export default function HeaderGreeting({ greeting = "Good Evening" }) {
  return (
    <header className="hero">
      <div className="orb" />
      <div className="hero-text">
        <div className="title">{greeting}, Mini AI.</div>
        <div className="subtitle">Can I help you with anything ?</div>
      </div>
    </header>
  );
}
