"use client";
import { useEffect, useRef } from "react";

interface Props {
  value: string;
  onChange: (v: string) => void;
  placeholder?: string;
  autoFocus?: boolean;
}

export default function SearchBar({ value, onChange, placeholder = "Search prompts…", autoFocus }: Props) {
  const ref = useRef<HTMLInputElement>(null);

  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if ((e.key === "/" || (e.metaKey && e.key === "k")) && document.activeElement !== ref.current) {
        e.preventDefault();
        ref.current?.focus();
      }
    };
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, []);

  return (
    <div style={{ position: "relative", width: "100%" }}>
      <input
        ref={ref}
        autoFocus={autoFocus}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        style={{
          width: "100%",
          background: "var(--bg-input)",
          border: "1px solid var(--border)",
          borderRadius: "8px",
          padding: "0.65rem 3rem 0.65rem 1rem",
          color: "var(--text)",
          fontSize: "1rem",
          fontFamily: "inherit",
          outline: "none",
          transition: "border-color 0.15s",
        }}
        onFocus={(e) => (e.currentTarget.style.borderColor = "var(--accent-lt)")}
        onBlur={(e) => (e.currentTarget.style.borderColor = "var(--border)")}
      />
      <kbd style={{
        position: "absolute", right: "0.75rem", top: "50%", transform: "translateY(-50%)",
        fontSize: "0.7rem", color: "var(--text-muted)",
        background: "var(--border)", borderRadius: "3px", padding: "1px 5px",
        pointerEvents: "none",
      }}>
        /
      </kbd>
    </div>
  );
}
