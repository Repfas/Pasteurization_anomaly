"use client"; // this page runs in the browser: it has state and buttons

import { useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

// all answerable from the three dmarts
const EXAMPLES = [
  ["🛡️", "Which batches violated the CCP?"],
  ["⚠️", "Which batches have a suspect quality?"],
  ["🔧", "Which batches had a frozen sensor?"],
  ["📈", "Which batches are anomalies in process safety?"],
  ["⏱️", "What is the average batch duration per month?"],
  ["🌡️", "What was the lowest hold temperature in each month?"],
];

const STORAGE_KEY = "moo-chats"; // history lives in this browser, one list per user

async function askApi(question, previousId) {
  const response = await fetch("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, previous_id: previousId }),
  });
  if (response.status === 401) window.location.href = "/login"; // session expired
  return response.ok ? response.json() : null;
}

export default function Home() {
  const [chats, setChats] = useState([]); // newest first: {id, title, messages, previousId}
  const [activeId, setActiveId] = useState(null); // null = welcome screen
  const [loadingId, setLoadingId] = useState(null); // chat waiting for an answer
  const [ready, setReady] = useState(false);
  const [user, setUser] = useState(null);
  const [input, setInput] = useState("");
  const bottom = useRef(null);

  const active = chats.find((chat) => chat.id === activeId);
  const messages = active?.messages ?? [];
  const loading = loadingId !== null;

  // read the saved history once, then save it on every change
  useEffect(() => {
    fetch("/api/me")
      .then((response) => response.json())
      .then((data) => {
        if (!data.user) {
          window.location.href = "/login";
          return;
        }
        setUser(data.user);
        try {
          setChats(JSON.parse(localStorage.getItem(`${STORAGE_KEY}:${data.user}`)) ?? []);
        } catch {
          // unreadable history: start empty
        }
        setReady(true);
      });
  }, []);

  useEffect(() => {
    if (ready) localStorage.setItem(`${STORAGE_KEY}:${user}`, JSON.stringify(chats));
  }, [chats, ready, user]);

  useEffect(() => {
    bottom.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages.length, loadingId]);

  async function send(question) {
    if (!question.trim() || loading || !ready) return;
    const id = active?.id ?? String(Date.now());
    const previousId = active?.previousId ?? null;
    const userMessage = { role: "user", text: question };

    setChats((old) =>
      active
        ? old.map((c) => (c.id === id ? { ...c, messages: [...c.messages, userMessage] } : c))
        : [{ id, title: question, messages: [userMessage], previousId: null }, ...old]
    );
    setActiveId(id);
    setInput("");
    setLoadingId(id);

    let data = null;
    try {
      data = await askApi(question, previousId);
      // Gemini forgets old conversations after a while: retry as a fresh one
      if (!data && previousId) data = await askApi(question, null);
    } catch {
      // network error: show the sorry message below
    }

    const answer = data?.answer ?? "Sorry, I could not answer right now. Please try again in a moment.";
    setChats((old) =>
      old.map((c) =>
        c.id === id
          ? {
              ...c,
              messages: [...c.messages, { role: "assistant", text: answer, failed: !data }],
              previousId: data ? data.previous_id : c.previousId,
              title: data?.title || c.title, // follows the current topic
            }
          : c
      )
    );
    setLoadingId(null);
  }

  async function logout() {
    await fetch("/api/logout", { method: "POST" });
    window.location.href = "/login";
  }

  function deleteChat(id) {
    setChats((old) => old.filter((c) => c.id !== id));
    if (id === activeId) setActiveId(null);
  }

  return (
    <div className="layout">
      <aside className="sidebar">
        <div className="brand">
          <img className="logo" src="/logo.png" alt="" />
          <div>
            <strong>Prof. Moo</strong>
            <small>Your Milk AI Assistant</small>
          </div>
        </div>

        <button className="new-chat" onClick={() => setActiveId(null)}>
          ＋ New Chat
        </button>

        <div className="history">
          <h4>Chat History</h4>
          {chats.length === 0 && <p>No chats yet.</p>}
          {chats.map((chat) => (
            <div key={chat.id} className={chat.id === activeId ? "item active" : "item"}>
              <button className="title" onClick={() => setActiveId(chat.id)} title={chat.title}>
                {chat.title}
              </button>
              <button
                onClick={() => deleteChat(chat.id)}
                disabled={chat.id === loadingId}
                aria-label="Delete chat"
              >
                ✕
              </button>
            </div>
          ))}
        </div>

        <div className="account">
          <span>👤 {user}</span>
          <button onClick={logout}>Log out</button>
        </div>

        <footer>
          Data: January to June 2026.
          <br />
          AI answers can be wrong. QA makes the final decision.
        </footer>
      </aside>

      <main className={messages.length > 0 ? "chatting" : ""}>
        {messages.length > 0 && (
          <header>
            <img src="/moo/checklist.png" alt="" />
            <div>
              <strong>Professor Moo</strong>
              <small>Answers from your batch data, January to June 2026</small>
            </div>
          </header>
        )}
        <div className="scroll">
          {messages.length === 0 ? (
            <>
              <section className="hero">
                <img src="/moo/wave.png" alt="Professor Moo" />
                <div>
                  <h1>Moo there! <img className="moo-hand" src="/moo/hand-wave.png" alt="" /></h1>
                  <h2>
                    I&apos;m <mark>Professor Moo</mark>,<br />
                    your AI partner in <br />
                    <b>milk pasteurization.</b>
                  </h2>
                  <p>From raw milk to smarter insights, I&apos;m here to help!</p>
                </div>
              </section>

              <section className="examples">
                <h3>✨ Got questions? I&apos;ve got the moo-swers!</h3>
                <div className="cards">
                  {EXAMPLES.map(([icon, question]) => (
                    <button key={question} onClick={() => send(question)}>
                      <span>{icon}</span>
                      {question}
                    </button>
                  ))}
                </div>
              </section>
            </>
          ) : (
            <section className="chat">
              {messages.map((message, i) => (
                <div key={i} className={`row ${message.role}`}>
                  {message.role === "assistant" && (
                    <img src={message.failed ? "/moo/think.png" : "/moo/idea.png"} alt="Professor Moo" />
                  )}
                  <div className={`bubble ${message.role}`}>
                    <ReactMarkdown remarkPlugins={[remarkGfm]}>{message.text}</ReactMarkdown>
                  </div>
                </div>
              ))}
              {loadingId === activeId && (
                <div className="row assistant thinking">
                  <span className="poses">
                    <img src="/moo/think.png" alt="" />
                    <img src="/moo/laptop.png" alt="" />
                  </span>
                  <div className="bubble assistant">
                    Professor Moo is thinking
                    <span className="dots"><i /><i /><i /></span>
                  </div>
                </div>
              )}
              <div ref={bottom} />
            </section>
          )}
        </div>

        {messages.length > 0 && (
          <div className="chips">
            {EXAMPLES.map(([icon, question]) => (
              <button key={question} onClick={() => send(question)} disabled={loading}>
                {icon} {question}
              </button>
            ))}
          </div>
        )}

        <form
          className="ask"
          onSubmit={(event) => {
            event.preventDefault();
            send(input);
          }}
        >
          <span>✨</span>
          <input
            value={input}
            onChange={(event) => setInput(event.target.value)}
            placeholder="Ask about milk pasteurization..."
            maxLength={1000}
          />
          <button type="submit" disabled={loading || !input.trim()} aria-label="Send">
            ➤
          </button>
        </form>
      </main>
    </div>
  );
}
