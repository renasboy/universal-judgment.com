import { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Moon,
  Sun,
  Search,
  Plus,
  Globe,
  Bookmark,
  Clock3,
  Trophy,
  ChevronDown,
  ChevronRight,
  ThumbsUp,
  ThumbsDown,
  Share2,
  Flag,
  X,
  WifiOff,
  ArrowRight,
  UserRound,
  Layers,
  CalendarDays,
  Scale,
} from "lucide-react";
import "@fontsource/anton/latin-400.css";
import "@fontsource-variable/manrope/index.css";
import "./style.css";
import { Hand } from "./Art";
import { icons } from "./icons";

type Subject = {
  path: string;
  photo: string;
  id: number;
  name: string;
  italian: string;
  kind: string;
  description: string;
  icon: string;
  up: number;
  down: number;
  net: number;
};
type Review = {
  reaction: number;
  likes: number;
  dislikes: number;
  replies: { body: string; mine: boolean; updated: string }[];
  signed: boolean;
  author: Pick<Subject, "name" | "path" | "photo"> | null;
  id: number;
  score: number;
  body: string;
  qualities: Record<string, number>;
  updated: string;
};
type Detail = Subject & {
  history: { net: number; created: string }[];
  rating: number | null;
  detailed: number;
  averages: Record<string, number>;
  saved: boolean;
  mine: Review | null;
  reviews: Review[];
};
type Board = {
  updates: { score: number; updated: string }[];
  me: Subject | null;
  csrf: string;
  provider: string;
  providers: string[];
  avatar: string;
  items?: Subject[];
  good: Subject[];
  bad: Subject[];
  neutral: Subject[];
};
const route = () =>
  location.pathname.startsWith("/profile/")
    ? Number(location.pathname.split("/")[2])
    : /^#[0-9]{1,15}$/.test(location.hash)
      ? Number(location.hash.slice(1))
      : 0;
async function api<T>(url: string, csrf?: string, body?: object): Promise<T> {
  const res = await fetch(
    "/api/" + url,
    body
      ? {
          method: "POST",
          headers: {
            "X-CSRFToken": csrf || "",
            "Content-Type": "application/json",
          },
          body: JSON.stringify(body),
        }
      : {},
  );
  if (!res.ok) throw res.status;
  return res.json();
}
function App() {
  const [it, setIt] = useState(
    (localStorage.lang || navigator.language).startsWith("it"),
  );
  const t = (en: string, italian: string) => (it ? italian : en);
  const lang = t("en", "it");
  const [signed, setSigned] = useState(false);
  const [dark, setDark] = useState(localStorage.theme === "dark");
  useEffect(() => {
    document.documentElement.dataset.theme = localStorage.theme = dark
      ? "dark"
      : "light";
  }, [dark]);
  const [mode, setMode] = useState("rank"),
    [kind, setKind] = useState(""),
    [period, setPeriod] = useState(""),
    [q, setQ] = useState("");
  const [side, setSide] = useState("good");
  const [limit, setLimit] = useState(5),
    [refresh, setRefresh] = useState(0);
  const [board, setBoard] = useState<Board>(),
    [failed, setFailed] = useState(false);
  const [modal, setModal] = useState(
    location.search.includes("login=failed") ? "login" : "",
  );
  const [id, setId] = useState(route),
    [item, setItem] = useState<Detail>();
  const [score, setScore] = useState(0),
    [body, setBody] = useState(""),
    [stars, setStars] = useState<Record<string, number>>({});
  const [note, setNote] = useState(""),
    [busy, setBusy] = useState(false);
  const dialog = useRef<HTMLDialogElement>(null);
  const categories: Record<string, string> = {
    person: t("People", "Persone"),
    business: t("Businesses", "Aziende"),
    place: t("Places", "Luoghi"),
    product: t("Products", "Prodotti"),
    food: t("Food & drink", "Cibo e bevande"),
    culture: t("Entertainment", "Spettacolo"),
    other: t("Other", "Altro"),
  };
  const qualities: Record<string, string> = {
    appearance: t("Appearance", "Aspetto"),
    intelligence: t("Intelligence", "Intelligenza"),
    honesty: t("Honesty", "Onestà"),
    professionalism: t("Professionalism", "Professionalità"),
    sensitivity: t("Sensitivity", "Sensibilità"),
    quality: t("Quality", "Qualità"),
    trust: t("Reliability", "Affidabilità"),
    value: t("Value", "Convenienza"),
    service: t("Service", "Servizio"),
    respect: t("Respect", "Rispetto"),
  };
  const modes: Record<string, string> = {
    rank: t("Rankings", "Classifiche"),
    latest: t("Latest", "Recenti"),
    saved: t("Saved", "Salvati"),
    popular: t("Most judged", "Più giudicati"),
    recommended: t("Recommended", "Consigliati"),
  };
  const add = t("Add subject", "Aggiungi"),
    login = t("Sign in", "Accedi"),
    report = t("Report", "Segnala"),
    error = t(
      "Something went wrong. Please try again.",
      "Si è verificato un errore. Riprova.",
    );
  const guest = !board || board.provider === "guest";
  const title = (s: Subject) => (it && s.italian) || s.name;
  const fmt = (n: number) => n.toLocaleString(lang);
  const reload = () => setRefresh((r) => r + 1);
  useEffect(() => {
    document.documentElement.lang = lang;
    localStorage.lang = lang;
  }, [lang]);
  useEffect(() => {
    let current = true;
    const timer = setTimeout(
      () =>
        api<Board>(
          "board?" +
            new URLSearchParams({
              lang,
              mode,
              period,
              kind,
              q,
              limit: String(limit),
            }),
        )
          .then((b) => {
            if (current) {
              setBoard(b);
              setFailed(false);
            }
          })
          .catch(() => {
            if (current) setFailed(true);
          }),
      q ? 200 : 0,
    );
    return () => {
      current = false;
      clearTimeout(timer);
    };
  }, [mode, period, kind, q, limit, refresh, lang]);
  useEffect(() => {
    const onHash = () => setId(route());
    window.addEventListener("popstate", onHash);
    window.addEventListener("hashchange", onHash);
    return () => {
      window.removeEventListener("popstate", onHash);
      window.removeEventListener("hashchange", onHash);
    };
  }, []);
  function loadDraft(s: Detail) {
    setSigned(!!s.mine?.signed);
    setScore(s.mine?.score || 0);
    setStars(s.mine?.qualities || {});
    setBody(s.mine?.body || "");
  }
  useEffect(() => {
    if (!id) {
      setModal((m) => (m === "subject" ? "" : m));
      return;
    }
    let current = true;
    setModal("subject");
    setItem(undefined);
    setNote("");
    api<Detail>("subjects/" + id)
      .then((s) => {
        if (current) {
          setItem(s);
          loadDraft(s);
        }
      })
      .catch(() => {
        if (current) setNote(error);
      });
    return () => {
      current = false;
    };
  }, [id]);
  useEffect(() => {
    if (modal) {
      dialog.current?.showModal();
      dialog.current?.scrollTo(0, 0);
    } else dialog.current?.close();
  }, [modal]);
  function openSubject(s: { path: string; id: number }) {
    history.pushState(null, "", s.path);
    setId(s.id);
  }
  useEffect(() => {
    document.title =
      item && id ? title(item) + " · Universal Judgment" : "Universal Judgment";
  }, [item, id, it]);
  function close() {
    if (busy) return;
    history.replaceState(null, "", "/");
    setId(0);
    setModal("");
    setNote("");
  }
  function navigate(key: string) {
    setQ("");
    setMode(key);
    setLimit(5);
    setPeriod("");
    setKind("");
  }
  async function act(action: string, extra = {}) {
    if (!board || busy) return;
    setBusy(true);
    setNote("");
    try {
      if (action === "unpublish") {
        if (
          confirm(
            t(
              "Hide your public profile and remove your name from reviews?",
              "Nascondere il profilo e rimuovere la firma dalle recensioni?",
            ),
          )
        ) {
          await api("unpublish", board.csrf, {});
          location.assign("/");
        }
        return;
      }
      if (action === "logout") {
        await api("logout", board.csrf, {});
        location.assign("/");
        return;
      }
      if (action === "create") {
        const data = await api<{ id: number; path: string }>(
          "subjects",
          board.csrf,
          extra,
        );
        navigate("rank");
        setSide("neutral");
        openSubject(data);
      } else {
        const data = await api<Detail>("subjects/" + id, board.csrf, {
          action,
          ...extra,
        });
        setItem(data);
        if (action === "vote" || action === "remove")
          setSide(data.net > 0 ? "good" : data.net < 0 ? "bad" : "neutral");
        if (action === "vote" || action === "remove") {
          loadDraft(data);
          setNote(
            action === "vote"
              ? t("Judgment saved!", "Giudizio salvato!") +
                  " · " +
                  t("Net score", "Punteggio") +
                  " " +
                  (data.net > 0 ? "+" : "") +
                  data.net
              : t("Judgment removed", "Giudizio rimosso"),
          );
        }
        if (action === "report")
          setNote(t("Report received", "Segnalazione ricevuta"));
      }
      reload();
    } catch (e) {
      setNote(
        e === 409
          ? t(
              "Already listed in this category.",
              "Già presente in questa categoria.",
            )
          : e === 429
            ? t("Try again in an hour.", "Riprova tra un’ora.")
            : error,
      );
    } finally {
      setBusy(false);
    }
  }
  async function share() {
    try {
      if (navigator.share) await navigator.share({ url: location.href });
      else {
        await navigator.clipboard.writeText(location.href);
        setNote(t("Link copied", "Link copiato"));
      }
    } catch {
      setNote(location.href);
    }
  }
  function avatar(s: Subject) {
    return (
      <span className={"avatar " + s.icon}>
        <svg
          className="badge"
          viewBox="0 0 48 22"
          role="img"
          aria-label={
            s.net > 0 ? good : s.net < 0 ? bad : t("Purgatory", "Purgatorio")
          }
        >
          {s.net > 0 ? (
            <g transform="rotate(-11 24 11)">
              <ellipse
                cx="24"
                cy="10"
                rx="14"
                ry="4.5"
                stroke="#996113"
                strokeWidth="5.5"
                fill="none"
              />
              <ellipse
                cx="24"
                cy="10"
                rx="14"
                ry="4.5"
                stroke="#ffda76"
                strokeWidth="3"
                fill="none"
              />
            </g>
          ) : s.net < 0 ? (
            <path
              fill="#f46272"
              stroke="#952e48"
              strokeWidth="1.7"
              strokeLinejoin="round"
              d="M5 21 Q0 16 3 3 Q7 12 16 12 Z M43 21 Q48 16 45 3 Q41 12 32 12 Z"
            />
          ) : (
            <g transform="rotate(13 24 12)">
              <circle cx="24" cy="11" r="10" fill="#7464cd" />
              <text
                x="24"
                y="17"
                textAnchor="middle"
                fill="white"
                fontSize="16"
                fontWeight="900"
              >
                ?
              </text>
            </g>
          )}
        </svg>
        {s.photo ? (
          <img
            className="portrait"
            src={s.photo}
            alt=""
            referrerPolicy="no-referrer"
          />
        ) : s.icon === "wifi" ? (
          <WifiOff />
        ) : icons[s.icon] ? (
          <img src={icons[s.icon]} alt="" />
        ) : (
          title(s)[0]
        )}
      </span>
    );
  }
  const options = Object.entries(categories).map(([v, label]) => (
    <option key={v} value={v}>
      {label}
    </option>
  ));
  const good = t("Heaven", "Paradiso"),
    bad = t("Hell", "Inferno");
  function list(rows: Subject[], side: string) {
    const ranked = ["good", "bad"].includes(side);
    return (
      <section className={side} key={side}>
        {side !== "items" && (
          <h3>
            {ranked ? <Hand small down={side === "bad"} /> : <Scale />}
            {side === "good"
              ? good
              : side === "bad"
                ? bad
                : t("Purgatory", "Purgatorio")}
            <small>{t("Net score", "Punteggio")}</small>
          </h3>
        )}
        {!rows.length && (
          <p className="empty">
            {mode === "saved"
              ? t(
                  "Use the bookmark on a subject to save it here.",
                  "Usa il segnalibro per salvare un soggetto qui.",
                )
              : t("No entries yet.", "Nessun risultato.")}{" "}
            <button onClick={() => setModal("add")}>{add}</button>
          </p>
        )}
        {rows.slice(0, limit).map((s, i) => (
          <a
            href={s.path}
            onClick={(e) => {
              if (!e.metaKey && !e.ctrlKey && !e.shiftKey) {
                e.preventDefault();
                openSubject(s);
              }
            }}
            key={s.id}
            className="row"
          >
            {ranked && <b className="rank">{String(i + 1).padStart(2, "0")}</b>}
            {avatar(s)}
            <span className="name">
              {title(s)}
              <small>
                {categories[s.kind]} · {fmt(s.up + s.down)} {t("votes", "voti")}
              </small>
            </span>
            <strong className={s.net > 0 ? "plus" : s.net < 0 ? "minus" : ""}>
              {s.net > 0 ? "+" : ""}
              {fmt(s.net)}
            </strong>
            <ChevronRight size={18} />
          </a>
        ))}
        {rows.length > limit && limit < 500 && (
          <button className="more" onClick={() => setLimit(limit + 5)}>
            {t("Show more", "Mostra altri")}
            <ChevronDown size={16} />
          </button>
        )}
      </section>
    );
  }
  const search = t(
    "Search people, businesses, places, anything…",
    "Cerca persone, aziende, luoghi e altro…",
  );
  return (
    <>
      <header>
        <div className="wrap">
          <a href="/" className="brand">
            <Hand small />
            <Hand small down />
            <span>
              Universal
              <br />
              Judgment
            </span>
          </a>
          <nav>
            {[Trophy, Clock3, Bookmark].map((Icon, i) => {
              const k = Object.keys(modes)[i];
              return (
                <button
                  key={k}
                  aria-pressed={mode === k && !q}
                  onClick={() => navigate(k)}
                >
                  <Icon size={18} />
                  {modes[k]}
                </button>
              );
            })}
          </nav>
          <button
            className="theme"
            onClick={() => setDark(!dark)}
            aria-label={
              dark
                ? t("Light theme", "Tema chiaro")
                : t("Dark theme", "Tema scuro")
            }
          >
            {dark ? <Sun size={18} /> : <Moon size={18} />}
          </button>
          <button
            className="language"
            aria-label={t("Switch to Italian", "Passa a inglese")}
            onClick={() => setIt(!it)}
          >
            <Globe size={17} />
            {lang.toUpperCase()}
          </button>
          <button className="solid" onClick={() => setModal("login")}>
            {board?.avatar ? (
              <img src={board.avatar} referrerPolicy="no-referrer" alt="" />
            ) : (
              <UserRound size={17} />
            )}
            {guest ? login : "Account"}
          </button>
        </div>
      </header>
      <div className="banner">
        <div className="wrap">
          <Hand />
          <div className="intro">
            <h1>
              {t("Judge", "Giudica")} <em>{t("anything.", "tutto.")}</em>
            </h1>
            <p>
              {t(
                "Vote it up or down. See where it ranks.",
                "Pollice in su o in giù? Scopri la classifica.",
              )}
            </p>
            <form
              role="search"
              onSubmit={(e) => {
                e.preventDefault();
                document.querySelector("main")?.scrollIntoView();
              }}
            >
              <Search />
              <input
                value={q}
                aria-label={search}
                placeholder={t("Search anything…", "Cerca qualsiasi cosa…")}
                maxLength={90}
                onChange={(e) => {
                  setQ(e.target.value);
                  setLimit(5);
                  setMode("rank");
                }}
              />
              {q ? (
                <button
                  type="button"
                  aria-label={t("Clear", "Cancella")}
                  onClick={() => setQ("")}
                >
                  <X />
                </button>
              ) : (
                <button aria-label={t("Search", "Cerca")}>
                  <ArrowRight />
                </button>
              )}
            </form>
          </div>
          <Hand down />
        </div>
      </div>
      <main className="wrap">
        <div className="tools">
          <h2>
            {q
              ? t("Search results", "Risultati")
              : mode === "rank"
                ? t("World rankings", "Classifiche mondiali")
                : mode === "latest"
                  ? t("Recently judged", "Giudicati di recente")
                  : modes[mode]}
          </h2>
          <label>
            <Layers />
            <select
              aria-label={t("Category", "Categoria")}
              value={kind}
              onChange={(e) => setKind(e.target.value)}
            >
              <option value="">
                {t("All categories", "Tutte le categorie")}
              </option>
              {options}
            </select>
            <ChevronDown />
          </label>
          <label>
            <CalendarDays />
            <select
              aria-label={t("Period", "Periodo")}
              value={period}
              onChange={(e) => setPeriod(e.target.value)}
            >
              <option value="">{t("All time", "Sempre")}</option>
              <option value="week">{t("7 days", "7 giorni")}</option>
              <option value="month">{t("30 days", "30 giorni")}</option>
            </select>
            <ChevronDown />
          </label>
          <button className="primary" onClick={() => setModal("add")}>
            <Plus size={19} />
            {add}
          </button>
        </div>
        {!q && mode !== "saved" && mode !== "latest" && (
          <div className="discovery">
            {["rank", "popular", "recommended"].map((k) => (
              <button
                key={k}
                aria-pressed={mode === k}
                onClick={() => {
                  setMode(k);
                  setLimit(5);
                }}
              >
                {k === "rank" ? t("By verdict", "Per verdetto") : modes[k]}
              </button>
            ))}
          </div>
        )}
        {failed ? (
          <button onClick={reload}>{error}</button>
        ) : !board ? (
          "…"
        ) : board.items ? (
          list(board.items, "items")
        ) : (
          <div className={"columns show-" + side}>
            <div className="jump">
              {[good, bad, t("Purgatory", "Purgatorio")].map((label, i) => {
                const key = ["good", "bad", "neutral"][i];
                return (
                  <button
                    key={key}
                    aria-pressed={side === key}
                    onClick={() => setSide(key)}
                  >
                    {label}
                  </button>
                );
              })}
            </div>
            {list(board.good, "good")}
            {list(board.bad, "bad")}
            {list(board.neutral, "neutral")}
          </div>
        )}
        <footer>
          Universal Judgment © 2026 ·{" "}
          <a href="https://github.com/jdecked/twemoji">Twemoji</a>{" "}
          <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>
        </footer>
      </main>
      <dialog
        ref={dialog}
        onCancel={(e) => {
          e.preventDefault();
          close();
        }}
        aria-labelledby="heading"
      >
        <button
          className="close"
          aria-label={t("Close", "Chiudi")}
          onClick={close}
        >
          <X />
        </button>
        {modal === "login" && (
          <>
            <h2 id="heading">{guest ? login : "Account"}</h2>
            {!guest ? (
              <>
                <p>{board.provider}</p>
                {board.me ? (
                  <>
                    <h4>{t("My reputation", "La mia reputazione")}</h4>
                    <a className="row" href={board.me.path}>
                      {avatar(board.me)}
                      {title(board.me)} ·{" "}
                      {board.me.net > 0
                        ? good
                        : board.me.net < 0
                          ? bad
                          : t("Purgatory", "Purgatorio")}{" "}
                      ({board.me.net}) <ChevronRight />
                    </a>
                    <p>
                      {board.me.up} ↑ · {board.me.down} ↓
                    </p>
                    <h4>
                      {t(
                        "Recent votes on my profile",
                        "Voti recenti sul mio profilo",
                      )}
                    </h4>
                    {board.updates.length
                      ? board.updates.map((u, i) => (
                          <p key={i}>
                            {u.score > 0 ? "↑" : "↓"}{" "}
                            {new Date(u.updated).toLocaleString(lang)}
                          </p>
                        ))
                      : t("No votes yet", "Nessun voto")}
                    <button className="more" onClick={() => act("unpublish")}>
                      {t("Unpublish profile", "Nascondi profilo")}
                    </button>
                  </>
                ) : (
                  <button
                    className="primary"
                    onClick={() => setModal("personal")}
                  >
                    {t(
                      "Create my public profile",
                      "Crea il mio profilo pubblico",
                    )}
                  </button>
                )}
                <button className="solid" onClick={() => act("logout")}>
                  {t("Sign out", "Esci")}
                </button>
              </>
            ) : (
              <>
                {location.search && <p>{error}</p>}
                <p>
                  {t(
                    "Sign in before voting to access your votes and bookmarks across devices. Guest activity stays separate.",
                    "Accedi prima di votare per ritrovare voti e preferiti su tutti i dispositivi. Le attività da ospite restano separate.",
                  )}
                </p>
                <p>
                  {t(
                    "We use your account ID, avatar and Facebook email if available. Instagram requires a Business or Creator account.",
                    "Usiamo ID, avatar ed email Facebook se disponibile. Instagram richiede un account Business o Creator.",
                  )}
                </p>
                {["Facebook", "Instagram"].map((p) =>
                  board?.providers.includes(p.toLowerCase()) ? (
                    <a
                      className="solid"
                      key={p}
                      href={"/auth/" + p.toLowerCase()}
                    >
                      {p}
                    </a>
                  ) : (
                    <button className="outline" disabled key={p}>
                      {p} · {t("Not configured", "Non configurato")}
                    </button>
                  ),
                )}
                <button className="more" onClick={close}>
                  {t("Continue as guest", "Continua come ospite")}
                </button>
              </>
            )}
          </>
        )}
        {(modal === "add" || modal === "personal") && (
          <form
            onSubmit={(e) => {
              e.preventDefault();
              const values = Object.fromEntries(new FormData(e.currentTarget));
              act("create", {
                ...values,
                personal: modal === "personal",
                photo: values.photo === "on",
              });
            }}
          >
            <h2 id="heading">
              {modal === "personal"
                ? t("My public profile", "Il mio profilo pubblico")
                : add}
            </h2>
            <p>
              {t(
                "Use public information only. Leave out private details and minors.",
                "Usa solo informazioni pubbliche. Escludi dati privati e minori.",
              )}
            </p>
            <label>
              {t("Name", "Nome")}
              <input
                name="name"
                required
                minLength={2}
                maxLength={90}
                defaultValue={q}
              />
            </label>
            {modal === "personal" ? (
              <>
                <input type="hidden" name="kind" value="person" />
                <label className="check">
                  <input type="checkbox" name="photo" />
                  {t(
                    "Show my social avatar publicly",
                    "Mostra il mio avatar pubblicamente",
                  )}
                </label>
              </>
            ) : (
              <label>
                {t("Category", "Categoria")}
                <select name="kind" required defaultValue={kind}>
                  <option value="">{t("Select", "Seleziona")}</option>
                  {options}
                </select>
              </label>
            )}
            <label>
              {t("Recommend to", "Consiglia a")}
              <select name="audience">
                <option value="ww">{t("Everyone", "Tutti")}</option>
                <option value="it">Italiano</option>
                <option value="en">English</option>
              </select>
            </label>
            <label>
              {t("Description (optional)", "Descrizione (facoltativa)")}
              <textarea name="description" maxLength={300} />
            </label>
            <button className="primary" disabled={busy || !board}>
              {add}
              <ArrowRight size={18} />
            </button>
          </form>
        )}
        {modal === "subject" &&
          (!item ? (
            "…"
          ) : (
            <>
              <div className="identity">
                {avatar(item)}
                <h2 id="heading">{title(item)}</h2>
              </div>
              <p>
                {categories[item.kind]} · {t("All time", "Sempre")} · +
                {fmt(item.up)} / −{fmt(item.down)}
              </p>
              {item.description && <p>{item.description}</p>}
              <div className="actions">
                <button
                  aria-pressed={item.saved}
                  onClick={() => act("save", { value: !item.saved })}
                >
                  <Bookmark fill={item.saved ? "currentColor" : "none"} />
                  {item.saved ? modes.saved : t("Save", "Salva")}
                </button>
                <button onClick={share}>
                  <Share2 />
                  {t("Share", "Condividi")}
                </button>
                <button onClick={() => act("report")}>
                  <Flag />
                  {report}
                </button>
              </div>
              <div className="reputation">
                <strong>
                  {item.net > 0
                    ? good
                    : item.net < 0
                      ? bad
                      : t("Purgatory", "Purgatorio")}{" "}
                  · {item.net > 0 ? "+" : ""}
                  {item.net}
                </strong>
                {item.rating !== null && (
                  <>
                    <p>
                      {t("Detailed score", "Voto dettagliato")}{" "}
                      <b>{fmt(item.rating)} / 4</b> · {item.detailed}{" "}
                      {t("ratings", "valutazioni")}
                    </p>
                    {Object.entries(item.averages).map(([k, v]) => (
                      <div className="metric" key={k}>
                        <span>{qualities[k]}</span>
                        <meter min={0} max={4} value={v} />
                        <b>{fmt(v)}</b>
                      </div>
                    ))}
                  </>
                )}
              </div>
              {item.history.length > 0 && (
                <details className="history">
                  <summary>
                    {t("Score history", "Cronologia punteggio")}
                  </summary>
                  {item.history.map((h, i) => (
                    <p key={i}>
                      {new Date(h.created).toLocaleString(lang)} ·{" "}
                      <b>
                        {h.net > 0 ? "+" : ""}
                        {h.net}
                      </b>
                    </p>
                  ))}
                </details>
              )}
              <h4>{t("Your judgment", "Il tuo giudizio")}</h4>
              <div className="votes">
                {[ThumbsUp, ThumbsDown].map((Icon, i) => (
                  <button
                    key={i}
                    aria-pressed={score === (i ? -1 : 1)}
                    className={i ? "bad" : "good"}
                    onClick={() => setScore(i ? -1 : 1)}
                  >
                    <Icon />
                    {i
                      ? t("Thumbs down", "Pollice in giù")
                      : t("Thumbs up", "Pollice in su")}
                  </button>
                ))}
              </div>
              <textarea
                maxLength={800}
                value={body}
                onChange={(e) => setBody(e.target.value)}
                placeholder={t(
                  "Write a respectful review (optional)",
                  "Scrivi una recensione rispettosa (facoltativa)",
                )}
              />
              <details>
                <summary>
                  {t("Rate qualities", "Valuta le qualità")} · 0–4
                </summary>
                <p>
                  {t(
                    "Select a score again to clear it.",
                    "Seleziona di nuovo il voto per rimuoverlo.",
                  )}
                </p>
                {(item.kind === "person"
                  ? [
                      "appearance",
                      "intelligence",
                      "honesty",
                      "professionalism",
                      "sensitivity",
                      "respect",
                      "trust",
                    ]
                  : item.kind === "business"
                    ? ["quality", "service", "value"]
                    : ["quality", "value"]
                ).map((k) => (
                  <div className="stars" key={k}>
                    {qualities[k]}
                    {[1, 2, 3, 4, 5].map((v) => (
                      <button
                        key={v}
                        aria-pressed={stars[k] === v}
                        aria-label={qualities[k] + " " + (v - 1)}
                        onClick={() => {
                          const next = { ...stars };
                          if (next[k] === v) delete next[k];
                          else next[k] = v;
                          setStars(next);
                        }}
                      >
                        {v - 1}
                      </button>
                    ))}
                  </div>
                ))}
              </details>
              {board?.me && (
                <label className="check">
                  <input
                    type="checkbox"
                    checked={signed}
                    onChange={(e) => setSigned(e.target.checked)}
                  />
                  {t(
                    "Sign with my public profile",
                    "Firma con il mio profilo pubblico",
                  )}
                </label>
              )}
              <button
                className="primary"
                disabled={!score || busy || !board}
                onClick={() =>
                  act("vote", { score, body, signed, qualities: stars })
                }
              >
                {item.mine
                  ? t("Update judgment", "Aggiorna giudizio")
                  : t("Submit judgment", "Invia giudizio")}
              </button>
              {item.mine && (
                <button className="more" onClick={() => act("remove")}>
                  {t("Remove my vote", "Rimuovi il mio voto")}
                </button>
              )}
              <h4>{t("Latest reviews", "Recensioni recenti")}</h4>
              {!item.reviews.length &&
                t("No reviews yet", "Ancora nessuna recensione")}
              {item.reviews.map((r) => (
                <article key={r.id}>
                  <button
                    aria-label={report}
                    onClick={() => act("report", { review: r.id })}
                  >
                    <Flag size={16} />
                  </button>
                  {r.author && (
                    <a className="by" href={r.author.path}>
                      {r.author.photo && (
                        <img
                          src={r.author.photo}
                          referrerPolicy="no-referrer"
                          alt=""
                        />
                      )}
                      {r.author.name}
                    </a>
                  )}
                  {r.score > 0 ? (
                    <ThumbsUp size={18} />
                  ) : (
                    <ThumbsDown size={18} />
                  )}{" "}
                  {new Date(r.updated).toLocaleDateString(lang)}
                  <p>{r.body}</p>
                  {Object.entries(r.qualities).map(([k, v]) => (
                    <small key={k}>
                      {qualities[k]} {v - 1}/4{" "}
                    </small>
                  ))}
                  <div className="thread">
                    <button
                      aria-pressed={r.reaction === 1}
                      aria-label={t("Helpful", "Utile")}
                      onClick={() =>
                        act("react", {
                          review: r.id,
                          value: r.reaction === 1 ? 0 : 1,
                        })
                      }
                    >
                      <ThumbsUp size={15} />
                      {r.likes}
                    </button>
                    <button
                      aria-pressed={r.reaction === -1}
                      aria-label={t("Unhelpful", "Non utile")}
                      onClick={() =>
                        act("react", {
                          review: r.id,
                          value: r.reaction === -1 ? 0 : -1,
                        })
                      }
                    >
                      <ThumbsDown size={15} />
                      {r.dislikes}
                    </button>
                    <details>
                      <summary>
                        {t("Reply", "Rispondi")} ({r.replies.length})
                      </summary>
                      {r.replies.map((x, i) => (
                        <p key={i}>
                          {x.mine && <b>{t("You", "Tu")} · </b>}
                          {x.body}
                        </p>
                      ))}
                      <form
                        onSubmit={(e) => {
                          e.preventDefault();
                          act("reply", {
                            review: r.id,
                            body: new FormData(e.currentTarget).get("reply"),
                          });
                        }}
                      >
                        <textarea
                          name="reply"
                          maxLength={400}
                          placeholder={t(
                            "One public reply per review",
                            "Una risposta pubblica per recensione",
                          )}
                          defaultValue={
                            r.replies.find((x) => x.mine)?.body || ""
                          }
                        />
                        <button disabled={busy}>
                          {t("Save reply", "Salva risposta")}
                        </button>
                      </form>
                    </details>
                  </div>
                </article>
              ))}
            </>
          ))}
        {note && <div role="status">{note}</div>}
      </dialog>
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
