import React, { useState } from "react";
import { ChevronDown, ChevronRight } from "lucide-react";

/**
 * Render inline markdown (**bold**, *italic*, `code`) strictly as React elements
 * without any raw HTML injection.
 */
function renderInline(text, keyPrefix = "inl") {
  if (!text) return null;
  const tokens = [];
  const pattern = /(`[^`]+`|\*\*[^*]+\*\*|\*[^*]+\*)/g;
  let lastIdx = 0;
  let match;
  let partIdx = 0;

  while ((match = pattern.exec(text)) !== null) {
    if (match.index > lastIdx) {
      tokens.push(text.slice(lastIdx, match.index));
    }
    const token = match[0];
    const key = `${keyPrefix}-${partIdx++}`;
    if (token.startsWith("`") && token.endsWith("`")) {
      tokens.push(
        <code key={key} className="md-inline-code">
          {token.slice(1, -1)}
        </code>
      );
    } else if (token.startsWith("**") && token.endsWith("**")) {
      tokens.push(<strong key={key}>{renderInline(token.slice(2, -2), key)}</strong>);
    } else if (token.startsWith("*") && token.endsWith("*")) {
      tokens.push(<em key={key}>{renderInline(token.slice(1, -1), key)}</em>);
    }
    lastIdx = pattern.lastIndex;
  }

  if (lastIdx < text.length) {
    tokens.push(text.slice(lastIdx));
  }
  return tokens;
}

function AnswerToggle({ blocks, label }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="md-answer-wrap">
      <button
        type="button"
        onClick={() => setOpen((prev) => !prev)}
        aria-expanded={open}
        className={`md-answer-toggle ${open ? "open" : ""}`}
      >
        {open ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
        {open ? "Hide Answer" : label || "Show Answer"}
      </button>
      {open && (
        <div className="md-answer-body">
          {renderBlocks(blocks, "ans")}
        </div>
      )}
    </div>
  );
}

/**
 * Parse markdown lines into structured blocks (headings, code fences, lists,
 * blockquotes, paragraphs, and :::answer ... ::: toggle blocks).
 */
function parseBlocks(markdown) {
  const lines = String(markdown || "").replace(/\r\n/g, "\n").split("\n");
  const blocks = [];
  let i = 0;

  while (i < lines.length) {
    const line = lines[i];
    const trimmed = line.trim();

    if (!trimmed) {
      i += 1;
      continue;
    }

    if (trimmed.startsWith(":::answer")) {
      const label = trimmed.slice(":::answer".length).trim() || "Show Answer";
      const innerLines = [];
      i += 1;
      while (i < lines.length && lines[i].trim() !== ":::") {
        innerLines.push(lines[i]);
        i += 1;
      }
      if (i < lines.length && lines[i].trim() === ":::") {
        i += 1;
      }
      blocks.push({
        type: "answer",
        label,
        children: parseBlocks(innerLines.join("\n")),
      });
      continue;
    }

    if (trimmed.startsWith("```")) {
      const lang = trimmed.slice(3).trim();
      const codeLines = [];
      i += 1;
      while (i < lines.length && !lines[i].trim().startsWith("```")) {
        codeLines.push(lines[i]);
        i += 1;
      }
      if (i < lines.length && lines[i].trim().startsWith("```")) {
        i += 1;
      }
      blocks.push({ type: "code", lang, content: codeLines.join("\n") });
      continue;
    }

    const headingMatch = trimmed.match(/^(#{1,4})\s+(.+)$/);
    if (headingMatch) {
      blocks.push({
        type: "heading",
        level: headingMatch[1].length,
        text: headingMatch[2],
      });
      i += 1;
      continue;
    }

    if (trimmed.startsWith(">")) {
      const quoteLines = [];
      while (i < lines.length && lines[i].trim().startsWith(">")) {
        quoteLines.push(lines[i].trim().replace(/^>\s?/, ""));
        i += 1;
      }
      blocks.push({ type: "blockquote", text: quoteLines.join(" ") });
      continue;
    }

    if (/^[-*]\s+/.test(trimmed)) {
      const items = [];
      while (i < lines.length && /^[-*]\s+/.test(lines[i].trim())) {
        items.push(lines[i].trim().replace(/^[-*]\s+/, ""));
        i += 1;
      }
      blocks.push({ type: "ul", items });
      continue;
    }

    if (/^\d+\.\s+/.test(trimmed)) {
      const startMatch = trimmed.match(/^(\d+)\.\s+/);
      const start = startMatch ? Number(startMatch[1]) : 1;
      const items = [];
      while (i < lines.length && /^\d+\.\s+/.test(lines[i].trim())) {
        items.push(lines[i].trim().replace(/^\d+\.\s+/, ""));
        i += 1;
      }
      blocks.push({ type: "ol", start, items });
      continue;
    }

    const paraLines = [];
    while (i < lines.length) {
      const cur = lines[i].trim();
      if (
        !cur ||
        cur.startsWith("```") ||
        cur.startsWith(":::") ||
        /^#{1,4}\s+/.test(cur) ||
        cur.startsWith(">") ||
        /^[-*]\s+/.test(cur) ||
        /^\d+\.\s+/.test(cur)
      ) {
        break;
      }
      paraLines.push(cur);
      i += 1;
    }
    if (paraLines.length > 0) {
      blocks.push({ type: "paragraph", text: paraLines.join(" ") });
    }
  }

  return blocks;
}

function renderBlocks(blocks, keyPrefix = "blk") {
  return blocks.map((block, idx) => {
    const key = `${keyPrefix}-${idx}`;
    switch (block.type) {
      case "heading": {
        const Tag = `h${Math.min(Math.max(block.level, 1), 4)}`;
        return (
          <Tag key={key} className="md-heading">
            {renderInline(block.text, key)}
          </Tag>
        );
      }
      case "code":
        return (
          <div key={key} className="md-code-block">
            {block.lang && <div className="md-code-lang">{block.lang}</div>}
            <pre className="md-pre">
              <code>{block.content}</code>
            </pre>
          </div>
        );
      case "ul":
        return (
          <ul key={key} className="md-list">
            {block.items.map((item, itemIdx) => (
              <li key={`${key}-li-${itemIdx}`}>
                {renderInline(item, `${key}-li-${itemIdx}`)}
              </li>
            ))}
          </ul>
        );
      case "ol":
        return (
          <ol key={key} start={block.start || 1} className="md-list">
            {block.items.map((item, itemIdx) => (
              <li key={`${key}-ol-${itemIdx}`}>
                {renderInline(item, `${key}-ol-${itemIdx}`)}
              </li>
            ))}
          </ol>
        );
      case "blockquote":
        return (
          <blockquote key={key} className="md-blockquote">
            {renderInline(block.text, key)}
          </blockquote>
        );
      case "answer":
        return <AnswerToggle key={key} blocks={block.children} label={block.label} />;
      case "paragraph":
      default:
        return (
          <p key={key} className="md-paragraph">
            {renderInline(block.text, key)}
          </p>
        );
    }
  });
}

export default function MarkdownRenderer({ content }) {
  if (!content) return null;
  const blocks = parseBlocks(content);
  return <div className="markdown-notes">{renderBlocks(blocks)}</div>;
}
