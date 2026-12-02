// The top bar opens the chat on phones (where the floating button covered the content under it). Kept apart from
// ChatBot.jsx, which Home loads lazily.
export const OPEN_CHAT_EVENT = "deflood:open-chat";
// Pages that mount the chat (Riwayat does not).
export const CHAT_PAGES = new Set(["home", "alert", "reports", "about"]);
