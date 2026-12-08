
import { useCallback, useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import {
  MessageSquare,
  Plus,
  Trash2,
  Send,
  Copy,
  Check,
  Bot,
  User,
  Sparkles,
  Clock,
  Coins,
  Cpu,
  RefreshCw,
  PanelLeftClose,
  PanelLeftOpen,
  AlertCircle,
  Code2,
} from "lucide-react";

import {
  completePrompt,
  getConversations,
  createConversation,
  getConversation,
  deleteConversation,
} from "../services/api";

const SUGGESTIONS = [
  "Explain how binary search works with an example.",
  "Write a Python program to find the longest substring.",
  "Explain the architecture of a multi-agent AI system.",
];

const formatDate = (timestamp) => {
  if (!timestamp) return "";

  const date = new Date(timestamp * 1000);

  if (Number.isNaN(date.getTime())) return "";

  return date.toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
  });
};

const getErrorMessage = (error) => {
  const detail = error?.response?.data?.detail;

  if (typeof detail === "string") return detail;
  if (detail?.message) return detail.message;

  return error?.message || "Something went wrong. Please try again.";
};

export default function Playground() {
  const [conversations, setConversations] = useState([]);
  const [activeConversationId, setActiveConversationId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [prompt, setPrompt] = useState("");

  const [loading, setLoading] = useState(false);
  const [historyLoading, setHistoryLoading] = useState(true);
  const [error, setError] = useState("");

  const [temperature, setTemperature] = useState(0.2);
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [copiedMessage, setCopiedMessage] = useState(null);
  const [copiedCode, setCopiedCode] = useState(null);

  const bottomRef = useRef(null);
  const textareaRef = useRef(null);

  const refreshConversations = useCallback(async () => {
    try {
      const data = await getConversations();
      setConversations(Array.isArray(data) ? data : []);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setHistoryLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshConversations();
  }, [refreshConversations]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  const startNewConversation = () => {
    if (loading) return;

    setActiveConversationId(null);
    setMessages([]);
    setPrompt("");
    setError("");
    textareaRef.current?.focus();
  };

  const openConversation = async (conversationId) => {
    if (loading || conversationId === activeConversationId) return;

    setError("");
    setHistoryLoading(true);

    try {
      const data = await getConversation(conversationId);

      const conversationMessages =
        data?.messages ||
        data?.conversation?.messages ||
        [];

      setActiveConversationId(conversationId);
      setMessages(conversationMessages);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setHistoryLoading(false);
    }
  };

  const removeConversation = async (event, conversationId) => {
    event.stopPropagation();

    if (loading) return;

    const confirmed = window.confirm(
      "Delete this conversation permanently?"
    );

    if (!confirmed) return;

    try {
      await deleteConversation(conversationId);

      setConversations((previous) =>
        previous.filter((item) => item.id !== conversationId)
      );

      if (activeConversationId === conversationId) {
        setActiveConversationId(null);
        setMessages([]);
      }
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const sendMessage = async (event) => {
    event?.preventDefault();

    const userPrompt = prompt.trim();

    if (!userPrompt || loading) return;

    setError("");
    setPrompt("");
    setLoading(true);

    const optimisticUserMessage = {
      role: "user",
      content: userPrompt,
      temporary: true,
    };

    setMessages((previous) => [
      ...previous,
      optimisticUserMessage,
    ]);

    try {
      let conversationId = activeConversationId;

      // Create a conversation when the user sends the first prompt.
      if (!conversationId) {
        const created = await createConversation("New Conversation");

        conversationId = created.id || created.conversation_id;

        if (!conversationId) {
          throw new Error(
            "The server created a conversation but did not return its ID."
          );
        }

        setActiveConversationId(conversationId);
      }

      await completePrompt(
        userPrompt,
        temperature,
        conversationId
      );

      // Load the persisted messages from the backend.
      const conversationData = await getConversation(conversationId);

      const savedMessages =
        conversationData?.messages ||
        conversationData?.conversation?.messages ||
        [];

      setMessages(savedMessages);

      await refreshConversations();
    } catch (err) {
      setError(getErrorMessage(err));

      // Remove the optimistic message if the request failed.
      setMessages((previous) =>
        previous.filter((message) => !message.temporary)
      );
    } finally {
      setLoading(false);
      textareaRef.current?.focus();
    }
  };

  const copyText = async (text, messageId) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedMessage(messageId);

      setTimeout(() => setCopiedMessage(null), 1800);
    } catch {
      setError("Unable to copy. Check your browser clipboard permissions.");
    }
  };

  const copyCode = async (text, codeId) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedCode(codeId);

      setTimeout(() => setCopiedCode(null), 1800);
    } catch {
      setError("Unable to copy code.");
    }
  };

  const renderMessage = (message, index) => {
    const isUser = message.role === "user";
    const metadata =
      typeof message.metadata === "string"
        ? (() => {
            try {
              return JSON.parse(message.metadata);
            } catch {
              return {};
            }
          })()
        : message.metadata || {};

    const messageId = message.id || `${message.role}-${index}`;

    const markdownComponents = {
      pre({ children }) {
        const codeElement = Array.isArray(children)
          ? children[0]
          : children;

        const codeText =
          typeof codeElement?.props?.children === "string"
            ? codeElement.props.children
            : String(codeElement?.props?.children || "");

        const codeId = `${messageId}-${index}`;

        return (
          <div className="code-block-wrapper">
            <div className="code-block-toolbar">
              <span>
                <Code2 size={14} />
                Code
              </span>

              <button
                type="button"
                onClick={() => copyCode(codeText, codeId)}
              >
                {copiedCode === codeId ? (
                  <Check size={14} />
                ) : (
                  <Copy size={14} />
                )}
                {copiedCode === codeId ? "Copied" : "Copy code"}
              </button>
            </div>

            <pre>{children}</pre>
          </div>
        );
      },
    };

    return (
      <div
        className={`chat-message ${
          isUser ? "user-message" : "assistant-message"
        }`}
        key={messageId}
      >
        <div className="message-avatar">
          {isUser ? <User size={18} /> : <Bot size={18} />}
        </div>

        <div className="message-body">
          <div className="message-author">
            {isUser ? "You" : "MindPilot"}
            {!isUser && (message.model || metadata.model) && (
  <span className="message-model">
    <Cpu size={12} />
    {message.model || metadata.model}
  </span>
)}
          </div>

          <div className="markdown-response">
            {isUser ? (
              <p>{message.content}</p>
            ) : (
              <ReactMarkdown
                remarkPlugins={[remarkGfm]}
                components={markdownComponents}
              >
                {message.content || ""}
              </ReactMarkdown>
            )}
          </div>

          {!isUser && (
            <>
              <div className="message-actions">
                <button
                  type="button"
                  onClick={() =>
                    copyText(message.content || "", messageId)
                  }
                >
                  {copiedMessage === messageId ? (
                    <Check size={14} />
                  ) : (
                    <Copy size={14} />
                  )}
                  {copiedMessage === messageId ? "Copied" : "Copy"}
                </button>
              </div>

              {(metadata.latency_ms !== undefined ||
                metadata.total_tokens !== undefined ||
                metadata.cost !== undefined ||
                metadata.cached !== undefined) && (
                <div className="message-metadata">
                  {metadata.latency_ms !== undefined && (
                    <span>
                      <Clock size={13} />
                      {metadata.latency_ms} ms
                    </span>
                  )}

                  {metadata.total_tokens !== undefined && (
                    <span>
                      <Sparkles size={13} />
                      {metadata.total_tokens} tokens
                    </span>
                  )}

                  {metadata.cost !== undefined && (
                    <span>
                      <Coins size={13} />
                      ${Number(metadata.cost).toFixed(6)}
                    </span>
                  )}

                  {metadata.cached && (
                    <span className="cache-label">
                      <Check size={13} />
                      Cache hit
                    </span>
                  )}
                </div>
              )}

              {Array.isArray(metadata.fallbacks_tried) &&
                metadata.fallbacks_tried.length > 0 && (
                  <div className="message-fallback">
                    <RefreshCw size={13} />
                    Fallback used after{" "}
                    {metadata.fallbacks_tried.length} failed attempt(s)
                  </div>
                )}
            </>
          )}
        </div>
      </div>
    );
  };

  const activeConversation = conversations.find(
    (conversation) => conversation.id === activeConversationId
  );

  return (
    <div className="playground-layout">
      {sidebarOpen && (
        <aside className="conversation-sidebar">
          <div className="sidebar-heading">
            <div className="sidebar-brand">
              <Sparkles size={19} />
              <span>MindPilot</span>
            </div>

            <button
              className="icon-button"
              type="button"
              onClick={() => setSidebarOpen(false)}
              title="Close sidebar"
            >
              <PanelLeftClose size={18} />
            </button>
          </div>

          <button
            className="new-chat-button"
            type="button"
            onClick={startNewConversation}
            disabled={loading}
          >
            <Plus size={17} />
            New conversation
          </button>

          <div className="history-heading">
            <span>RECENT CONVERSATIONS</span>
            <MessageSquare size={14} />
          </div>

          <div className="conversation-list">
            {historyLoading && conversations.length === 0 ? (
              <div className="history-empty">Loading history...</div>
            ) : conversations.length === 0 ? (
              <div className="history-empty">
                No conversations yet.
                <br />
                Start a new chat!
              </div>
            ) : (
              conversations.map((conversation) => (
                <div
                  key={conversation.id}
                  className={`conversation-item ${
                    activeConversationId === conversation.id
                      ? "active"
                      : ""
                  }`}
                  onClick={() => openConversation(conversation.id)}
                  role="button"
                  tabIndex={0}
                  onKeyDown={(event) => {
                    if (event.key === "Enter") {
                      openConversation(conversation.id);
                    }
                  }}
                >
                  <MessageSquare size={16} />

                  <div className="conversation-item-info">
                    <span className="conversation-title">
                      {conversation.title || "New Conversation"}
                    </span>

                    <small>
                      {conversation.message_count || 0} messages
                      {conversation.updated_at
                        ? ` · ${formatDate(conversation.updated_at)}`
                        : ""}
                    </small>
                  </div>

                  <button
                    className="delete-conversation"
                    type="button"
                    title="Delete conversation"
                    onClick={(event) =>
                      removeConversation(event, conversation.id)
                    }
                  >
                    <Trash2 size={15} />
                  </button>
                </div>
              ))
            )}
          </div>

          <div className="sidebar-footer">
            <span className="status-dot" />
            Local Ollama models connected
          </div>
        </aside>
      )}

      <main className="playground-main">
        <header className="playground-topbar">
          <div className="topbar-left">
            {!sidebarOpen && (
              <button
                className="icon-button"
                type="button"
                onClick={() => setSidebarOpen(true)}
                title="Open sidebar"
              >
                <PanelLeftOpen size={19} />
              </button>
            )}

            <div>
              <h2>AI Playground</h2>
              <p>Chat with intelligently routed local models</p>
            </div>
          </div>

          <div className="auto-routing-badge">
            <span className="status-dot" />
            Auto routing enabled
          </div>
        </header>

        <section className="chat-area">
          {messages.length === 0 && !loading ? (
            <div className="chat-welcome">
              <div className="welcome-icon">
                <Sparkles size={30} />
              </div>

              <h1>What can I help you with?</h1>

              <p>
                MindPilot automatically selects the best available
                model for your request.
              </p>

              <div className="suggestion-list">
                {SUGGESTIONS.map((suggestion) => (
                  <button
                    type="button"
                    key={suggestion}
                    onClick={() => setPrompt(suggestion)}
                  >
                    <MessageSquare size={15} />
                    {suggestion}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <div className="messages-container">
              {activeConversation && (
                <div className="active-conversation-title">
                  {activeConversation.title}
                </div>
              )}

              {messages.map(renderMessage)}

              {loading && (
                <div className="chat-message assistant-message">
                  <div className="message-avatar">
                    <Bot size={18} />
                  </div>

                  <div className="message-body">
                    <div className="message-author">MindPilot</div>
                    <div className="thinking-indicator">
                      <span />
                      <span />
                      <span />
                      <small>Thinking...</small>
                    </div>
                  </div>
                </div>
              )}

              <div ref={bottomRef} />
            </div>
          )}
        </section>

        {error && (
          <div className="playground-error">
            <AlertCircle size={16} />
            <span>{error}</span>
            <button type="button" onClick={() => setError("")}>
              Dismiss
            </button>
          </div>
        )}

        <footer className="chat-composer-area">
          <form className="chat-composer" onSubmit={sendMessage}>
            <textarea
              ref={textareaRef}
              value={prompt}
              onChange={(event) => setPrompt(event.target.value)}
              placeholder="Message MindPilot..."
              rows={1}
              disabled={loading}
              onKeyDown={(event) => {
                if (
                  event.key === "Enter" &&
                  !event.shiftKey &&
                  !event.nativeEvent.isComposing
                ) {
                  event.preventDefault();
                  sendMessage(event);
                }
              }}
            />

            <button
              type="submit"
              disabled={!prompt.trim() || loading}
              title="Send message"
            >
              {loading ? (
                <RefreshCw size={18} className="spin" />
              ) : (
                <Send size={18} />
              )}
            </button>
          </form>

          <div className="composer-bottom">
            <label>
              Temperature
              <select
                value={temperature}
                onChange={(event) =>
                  setTemperature(Number(event.target.value))
                }
                disabled={loading}
              >
                <option value={0}>0.0 — Precise</option>
                <option value={0.2}>0.2 — Balanced</option>
                <option value={0.5}>0.5 — Creative</option>
                <option value={0.8}>0.8 — More creative</option>
                <option value={1}>1.0 — Experimental</option>
              </select>
            </label>

            <span>
              Enter to send · Shift + Enter for a new line
            </span>
          </div>
        </footer>
      </main>
    </div>
  );
}
