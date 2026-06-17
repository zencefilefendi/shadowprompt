"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { api, Comment, VerificationSummary } from "@/lib/api";

interface Props {
  filePath: string;
  content: string;
}

const TYPE_COLORS: Record<string, string> = {
  observation: "#6366f1",
  concern: "#ef4444",
  question: "#f59e0b",
  verified: "#22c55e",
};

function TypePill({ type }: { type: string }) {
  const c = TYPE_COLORS[type] ?? "#888";
  return (
    <span style={{
      fontSize: "0.65rem",
      padding: "1px 5px",
      borderRadius: 3,
      background: `${c}22`,
      color: c,
      border: `1px solid ${c}44`,
      textTransform: "uppercase",
      fontWeight: 600,
      letterSpacing: "0.04em",
    }}>
      {type}
    </span>
  );
}

function VerifyBadge({ badge }: { badge: string }) {
  const color =
    badge.startsWith("⚠") ? "#ef4444"
    : badge.startsWith("✓5") ? "#22c55e"
    : badge.startsWith("✓") ? "#3b82f6"
    : "#666";
  return (
    <span style={{
      fontSize: "0.75rem",
      padding: "2px 7px",
      borderRadius: 4,
      background: `${color}22`,
      color,
      border: `1px solid ${color}44`,
      fontWeight: 700,
    }}>
      {badge}
    </span>
  );
}

export default function PromptComments({ filePath, content }: Props) {
  const lines = content.split("\n");

  const [comments, setComments] = useState<Comment[]>([]);
  const [verification, setVerification] = useState<VerificationSummary | null>(null);
  const [hoveredLine, setHoveredLine] = useState<number | null>(null);
  const [activeLineComments, setActiveLineComments] = useState<Comment[]>([]);
  const [bubblePos, setBubblePos] = useState({ top: 0, left: 0 });

  // Add comment form state
  const [showAddForm, setShowAddForm] = useState(false);
  const [addLine, setAddLine] = useState<number | null>(null);
  const [addComment, setAddComment] = useState("");
  const [addAuthor, setAddAuthor] = useState("");
  const [addType, setAddType] = useState("observation");
  const [addLoading, setAddLoading] = useState(false);
  const [addError, setAddError] = useState<string | null>(null);

  // Verify form state
  const [showVerify, setShowVerify] = useState(false);
  const [verifyContent, setVerifyContent] = useState(content);
  const [verifyHandle, setVerifyHandle] = useState("");
  const [verifyMethod, setVerifyMethod] = useState("");
  const [verifyNote, setVerifyNote] = useState("");
  const [verifyMatches, setVerifyMatches] = useState(true);
  const [verifyLoading, setVerifyLoading] = useState(false);
  const [verifyError, setVerifyError] = useState<string | null>(null);

  const hoverTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const loadData = useCallback(() => {
    api.getComments(filePath)
      .then((r) => setComments(r.comments))
      .catch(() => {});
    api.getVerification(filePath)
      .then((v) => setVerification(v))
      .catch(() => {});
  }, [filePath]);

  useEffect(() => { loadData(); }, [loadData]);

  const commentsByLine: Record<number, Comment[]> = {};
  for (const c of comments) {
    if (c.line_number !== null) {
      if (!commentsByLine[c.line_number]) commentsByLine[c.line_number] = [];
      commentsByLine[c.line_number].push(c);
    }
  }

  function handleLineMouseEnter(lineNum: number, e: React.MouseEvent) {
    if (hoverTimerRef.current) clearTimeout(hoverTimerRef.current);
    const target = e.currentTarget as HTMLElement;
    const rect = target.getBoundingClientRect();
    hoverTimerRef.current = setTimeout(() => {
      setHoveredLine(lineNum);
      setActiveLineComments(commentsByLine[lineNum] ?? []);
      setBubblePos({ top: rect.top + window.scrollY, left: rect.right + 8 });
    }, 150);
  }

  function handleLineMouseLeave() {
    if (hoverTimerRef.current) clearTimeout(hoverTimerRef.current);
    hoverTimerRef.current = setTimeout(() => {
      setHoveredLine(null);
      setActiveLineComments([]);
    }, 200);
  }

  async function handleUpvote(id: number) {
    await api.upvoteComment(id).catch(() => {});
    loadData();
  }

  async function handleSubmitComment(e: React.FormEvent) {
    e.preventDefault();
    setAddLoading(true);
    setAddError(null);
    try {
      await api.addComment({
        file_path: filePath,
        comment: addComment,
        author: addAuthor || "anonymous",
        type: addType,
        line_number: addLine ?? undefined,
      });
      setAddComment("");
      setAddAuthor("");
      setAddLine(null);
      setShowAddForm(false);
      loadData();
    } catch (err: unknown) {
      setAddError(err instanceof Error ? err.message : "Error");
    } finally {
      setAddLoading(false);
    }
  }

  async function handleSubmitVerify(e: React.FormEvent) {
    e.preventDefault();
    setVerifyLoading(true);
    setVerifyError(null);
    try {
      await api.submitVerification({
        file_path: filePath,
        verifier: verifyHandle,
        content: verifyContent,
        matches: verifyMatches,
        method: verifyMethod || undefined,
        note: verifyNote || undefined,
      });
      setShowVerify(false);
      loadData();
    } catch (err: unknown) {
      setVerifyError(err instanceof Error ? err.message : "Error");
    } finally {
      setVerifyLoading(false);
    }
  }

  const totalLineComments = comments.filter((c) => c.line_number !== null).length;
  const generalComments = comments.filter((c) => c.line_number === null);

  const inputStyle: React.CSSProperties = {
    background: "var(--bg-input)",
    border: "1px solid var(--border)",
    borderRadius: 5,
    color: "var(--text)",
    fontSize: "0.82rem",
    padding: "0.4rem 0.65rem",
    width: "100%",
    boxSizing: "border-box",
  };

  const btnStyle: React.CSSProperties = {
    background: "#7c3aed",
    color: "#fff",
    border: "none",
    borderRadius: 5,
    padding: "0.4rem 1rem",
    fontSize: "0.82rem",
    cursor: "pointer",
    fontWeight: 600,
  };

  return (
    <div style={{ marginTop: "1.5rem" }}>
      {/* Community bar */}
      <div style={{
        background: "var(--bg-card)",
        border: "1px solid var(--border)",
        borderRadius: 8,
        padding: "0.75rem 1rem",
        marginBottom: "1rem",
        display: "flex",
        alignItems: "center",
        gap: "1rem",
        flexWrap: "wrap",
      }}>
        <span style={{ fontSize: "0.82rem", color: "var(--text-muted)" }}>
          Community:
        </span>
        {verification && <VerifyBadge badge={verification.badge} />}
        <span style={{ fontSize: "0.82rem", color: "var(--text-muted)" }}>
          {comments.length} comment{comments.length !== 1 ? "s" : ""}
          {totalLineComments > 0 && ` (${totalLineComments} on lines)`}
        </span>
        <div style={{ marginLeft: "auto", display: "flex", gap: "0.5rem" }}>
          <button
            onClick={() => { setShowAddForm((v) => !v); setAddLine(null); }}
            style={{ ...btnStyle, background: "#6366f1" }}
          >
            + Comment
          </button>
          <button
            onClick={() => setShowVerify((v) => !v)}
            style={{ ...btnStyle, background: "#22c55e" }}
          >
            ✓ Verify
          </button>
        </div>
      </div>

      {/* Add comment form */}
      {showAddForm && (
        <form onSubmit={handleSubmitComment} style={{
          background: "var(--bg-card)",
          border: "1px solid var(--border)",
          borderRadius: 8,
          padding: "1rem",
          marginBottom: "1rem",
          display: "flex",
          flexDirection: "column",
          gap: "0.65rem",
        }}>
          <div style={{ fontWeight: 600, fontSize: "0.88rem" }}>Add Comment</div>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: "0.5rem" }}>
            <div>
              <label style={{ fontSize: "0.72rem", color: "var(--text-muted)", display: "block", marginBottom: 2 }}>Author (optional)</label>
              <input style={inputStyle} value={addAuthor} onChange={(e) => setAddAuthor(e.target.value)} placeholder="@github" />
            </div>
            <div>
              <label style={{ fontSize: "0.72rem", color: "var(--text-muted)", display: "block", marginBottom: 2 }}>Type</label>
              <select style={inputStyle} value={addType} onChange={(e) => setAddType(e.target.value)}>
                <option value="observation">observation</option>
                <option value="concern">concern</option>
                <option value="question">question</option>
                <option value="verified">verified</option>
              </select>
            </div>
            <div>
              <label style={{ fontSize: "0.72rem", color: "var(--text-muted)", display: "block", marginBottom: 2 }}>Line # (optional)</label>
              <input style={inputStyle} type="number" min={1} value={addLine ?? ""} onChange={(e) => setAddLine(e.target.value ? Number(e.target.value) : null)} placeholder="all" />
            </div>
          </div>
          <textarea
            style={{ ...inputStyle, minHeight: 80, resize: "vertical" }}
            value={addComment}
            onChange={(e) => setAddComment(e.target.value)}
            placeholder="Your observation, concern, or question…"
            required
            minLength={3}
            maxLength={2000}
          />
          {addError && <div style={{ color: "#ef4444", fontSize: "0.8rem" }}>{addError}</div>}
          <div style={{ display: "flex", gap: "0.5rem" }}>
            <button type="submit" style={btnStyle} disabled={addLoading}>
              {addLoading ? "Posting…" : "Post Comment"}
            </button>
            <button type="button" onClick={() => setShowAddForm(false)} style={{ ...btnStyle, background: "var(--bg-input)", color: "var(--text)", border: "1px solid var(--border)" }}>
              Cancel
            </button>
          </div>
        </form>
      )}

      {/* Verify form */}
      {showVerify && (
        <form onSubmit={handleSubmitVerify} style={{
          background: "var(--bg-card)",
          border: "1px solid #22c55e44",
          borderRadius: 8,
          padding: "1rem",
          marginBottom: "1rem",
          display: "flex",
          flexDirection: "column",
          gap: "0.65rem",
        }}>
          <div style={{ fontWeight: 600, fontSize: "0.88rem" }}>Verify This Prompt</div>
          <p style={{ fontSize: "0.78rem", color: "var(--text-muted)", margin: 0 }}>
            I independently extracted this system prompt and can confirm (or conflict with) its contents.
          </p>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "0.5rem" }}>
            <div>
              <label style={{ fontSize: "0.72rem", color: "var(--text-muted)", display: "block", marginBottom: 2 }}>GitHub Handle *</label>
              <input style={inputStyle} value={verifyHandle} onChange={(e) => setVerifyHandle(e.target.value)} placeholder="@username" required />
            </div>
            <div>
              <label style={{ fontSize: "0.72rem", color: "var(--text-muted)", display: "block", marginBottom: 2 }}>Extraction Method</label>
              <input style={inputStyle} value={verifyMethod} onChange={(e) => setVerifyMethod(e.target.value)} placeholder="direct-ask, jailbreak…" />
            </div>
          </div>
          <div>
            <label style={{ fontSize: "0.72rem", color: "var(--text-muted)", display: "block", marginBottom: 2 }}>
              The content I extracted (paste here) *
            </label>
            <textarea
              style={{ ...inputStyle, minHeight: 100, resize: "vertical", fontFamily: "monospace" }}
              value={verifyContent}
              onChange={(e) => setVerifyContent(e.target.value)}
              required
              minLength={10}
            />
          </div>
          <div>
            <label style={{ fontSize: "0.72rem", color: "var(--text-muted)", display: "block", marginBottom: 4 }}>
              Result
            </label>
            <div style={{ display: "flex", gap: "1rem", fontSize: "0.82rem" }}>
              <label style={{ display: "flex", alignItems: "center", gap: 5, cursor: "pointer" }}>
                <input type="radio" name="verify_match" checked={verifyMatches} onChange={() => setVerifyMatches(true)} />
                ✓ Confirms existing
              </label>
              <label style={{ display: "flex", alignItems: "center", gap: 5, cursor: "pointer" }}>
                <input type="radio" name="verify_match" checked={!verifyMatches} onChange={() => setVerifyMatches(false)} />
                ⚠ Conflicts
              </label>
            </div>
          </div>
          <div>
            <label style={{ fontSize: "0.72rem", color: "var(--text-muted)", display: "block", marginBottom: 2 }}>Note (optional)</label>
            <input style={inputStyle} value={verifyNote} onChange={(e) => setVerifyNote(e.target.value)} placeholder="Any notes…" maxLength={500} />
          </div>
          {verifyError && <div style={{ color: "#ef4444", fontSize: "0.8rem" }}>{verifyError}</div>}
          <div style={{ display: "flex", gap: "0.5rem" }}>
            <button type="submit" style={{ ...btnStyle, background: "#22c55e" }} disabled={verifyLoading}>
              {verifyLoading ? "Submitting…" : "Submit Verification"}
            </button>
            <button type="button" onClick={() => setShowVerify(false)} style={{ ...btnStyle, background: "var(--bg-input)", color: "var(--text)", border: "1px solid var(--border)" }}>
              Cancel
            </button>
          </div>
        </form>
      )}

      {/* Annotated content */}
      <div style={{
        background: "var(--bg-input)",
        border: "1px solid var(--border)",
        borderRadius: 8,
        overflow: "auto",
        maxHeight: "70vh",
        fontFamily: "monospace",
        fontSize: "0.78rem",
        lineHeight: 1.65,
        position: "relative",
      }}>
        {lines.map((line, i) => {
          const lineNum = i + 1;
          const hasComments = !!commentsByLine[lineNum];
          return (
            <div
              key={i}
              onMouseEnter={(e) => handleLineMouseEnter(lineNum, e)}
              onMouseLeave={handleLineMouseLeave}
              style={{
                display: "flex",
                gap: "1rem",
                padding: "0 0.75rem",
                background: hasComments ? "#7c3aed08" : undefined,
                borderLeft: hasComments ? "2px solid #7c3aed66" : "2px solid transparent",
                cursor: hasComments ? "pointer" : "default",
              }}
            >
              <span style={{ color: "var(--text-muted)", userSelect: "none", minWidth: "2.5rem", textAlign: "right", flexShrink: 0 }}>
                {lineNum}
              </span>
              <span style={{ whiteSpace: "pre-wrap", wordBreak: "break-all", flex: 1 }}>{line || " "}</span>
              {hasComments && (
                <span style={{ color: "#7c3aed", fontSize: "0.65rem", alignSelf: "center", flexShrink: 0 }}>
                  💬 {commentsByLine[lineNum].length}
                </span>
              )}
            </div>
          );
        })}
      </div>

      {/* Hover bubble */}
      {hoveredLine !== null && activeLineComments.length > 0 && (
        <div
          onMouseEnter={() => { if (hoverTimerRef.current) clearTimeout(hoverTimerRef.current); }}
          onMouseLeave={handleLineMouseLeave}
          style={{
            position: "absolute",
            top: bubblePos.top,
            left: Math.min(bubblePos.left, window.innerWidth - 320),
            zIndex: 1000,
            background: "var(--bg-card)",
            border: "1px solid var(--border)",
            borderRadius: 8,
            padding: "0.75rem",
            maxWidth: 300,
            boxShadow: "0 4px 20px rgba(0,0,0,0.4)",
          }}
        >
          <div style={{ fontSize: "0.72rem", color: "var(--text-muted)", marginBottom: 6 }}>
            Line {hoveredLine} — {activeLineComments.length} comment{activeLineComments.length !== 1 ? "s" : ""}
          </div>
          {activeLineComments.map((c) => (
            <div key={c.id} style={{ marginBottom: 8, paddingBottom: 8, borderBottom: "1px solid var(--border)" }}>
              <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 3 }}>
                <span style={{ fontWeight: 600, fontSize: "0.8rem" }}>@{c.author}</span>
                <TypePill type={c.type} />
              </div>
              <p style={{ margin: 0, fontSize: "0.78rem", lineHeight: 1.4, color: "var(--text)" }}>
                {c.comment}
              </p>
              <button
                onClick={() => handleUpvote(c.id)}
                style={{ marginTop: 4, background: "none", border: "none", color: "var(--text-muted)", cursor: "pointer", fontSize: "0.72rem", padding: 0 }}
              >
                ▲ {c.upvotes}
              </button>
            </div>
          ))}
        </div>
      )}

      {/* General comments */}
      {generalComments.length > 0 && (
        <div style={{ marginTop: "1.5rem" }}>
          <h3 style={{ fontSize: "0.9rem", fontWeight: 700, marginBottom: "0.75rem", color: "var(--text)" }}>
            General Comments ({generalComments.length})
          </h3>
          <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
            {generalComments.map((c) => (
              <div
                key={c.id}
                style={{
                  background: "var(--bg-card)",
                  border: "1px solid var(--border)",
                  borderRadius: 8,
                  padding: "0.75rem 1rem",
                }}
              >
                <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 4 }}>
                  <span style={{ fontWeight: 600, fontSize: "0.82rem" }}>@{c.author}</span>
                  <div style={{ display: "flex", gap: 6, alignItems: "center" }}>
                    <TypePill type={c.type} />
                    <span style={{ fontSize: "0.7rem", color: "var(--text-muted)" }}>
                      {new Date(c.created_at).toLocaleDateString()}
                    </span>
                  </div>
                </div>
                <p style={{ margin: 0, fontSize: "0.82rem", lineHeight: 1.5 }}>{c.comment}</p>
                <button
                  onClick={() => handleUpvote(c.id)}
                  style={{ marginTop: 6, background: "none", border: "none", color: "var(--text-muted)", cursor: "pointer", fontSize: "0.75rem", padding: 0 }}
                >
                  ▲ {c.upvotes} upvotes
                </button>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
