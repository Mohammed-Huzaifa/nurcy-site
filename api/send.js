// Nurcy website form handler on Vercel (complaint, contact, hospital enquiry).
// Emails the message to the Nurcy team through Resend (https://resend.com). No database.
//
// Vercel environment variables:
//   RESEND_API_KEY  required
//   FORM_TO         comma-separated inboxes (default below)
//   FORM_FROM       sender, e.g. "Nurcy <no-reply@nurcy.com>" once nurcy.com is verified in Resend.
//                   Until then Resend only allows onboarding@resend.dev, sending to your own Resend login email.

const GRIEVANCE_EMAIL = "grievance@nurcy.com";
const DEFAULT_TO = "huzaifa@hoardy.ai";
const DEFAULT_FROM = "Nurcy website <onboarding@resend.dev>";

const KINDS = { complaint: "Complaint", contact: "Contact", partner: "Hospital enquiry" };
const COMPLAINT_CATS = {
  booking: "A booking or cancellation", payment: "A payment or receipt", refund: "A refund",
  conduct: "Conduct of a nurse or hospital staff", clinical: "The care given during a visit",
  safety: "A safety concern during or after a visit", privacy: "My personal data or privacy",
  app: "The app or website", other: "Something else",
};
const CONTACT_TOPICS = {
  question: "A question about Nurcy", app_help: "Help with the app", feedback: "Feedback or a suggestion",
  media: "Press or media", careers: "Working with Nurcy", other: "Something else",
};

// Best-effort limit per warm instance: 5 messages an hour per connection.
const hits = new Map();
function limited(ip) {
  const now = Date.now();
  const recent = (hits.get(ip) || []).filter((t) => t > now - 3600_000);
  if (recent.length >= 5) return true;
  recent.push(now);
  hits.set(ip, recent);
  return false;
}

const clean = (v, max) => String(v ?? "").replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/g, "").trim().slice(0, max);
const oneLine = (v) => v.replace(/[\r\n]+/g, " ").trim();

function istNow(offsetMs = 0) {
  return new Date(Date.now() + offsetMs).toLocaleString("en-IN", { timeZone: "Asia/Kolkata", dateStyle: "medium", timeStyle: "short" });
}
function reference(kind) {
  const d = new Date(Date.now() + 5.5 * 3600_000).toISOString().slice(2, 10).replace(/-/g, "");
  const n = String(Math.floor(Math.random() * 10000)).padStart(4, "0");
  return `${{ complaint: "CM", contact: "NW", partner: "NH" }[kind]}-${d}-${n}`;
}

async function sendMail({ to, subject, text, replyTo, from }) {
  const r = await fetch("https://api.resend.com/emails", {
    method: "POST",
    headers: { Authorization: `Bearer ${process.env.RESEND_API_KEY}`, "Content-Type": "application/json" },
    body: JSON.stringify({ from, to, subject, text, ...(replyTo ? { reply_to: replyTo } : {}) }),
  });
  return r.ok;
}

module.exports = async (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  if (req.method !== "POST") return res.status(405).json({ error: "Method not allowed." });
  const b = req.body && typeof req.body === "object" ? req.body : {};
  const fallback = `We couldn't send this just now. Please email ${GRIEVANCE_EMAIL}.`;

  if (clean(b.website, 200)) return res.status(200).json({ ok: true, reference: "NW-000000-0000" });

  const kind = clean(b.kind, 20);
  if (!KINDS[kind]) return res.status(400).json({ error: "Something went wrong. Please refresh and try again." });

  const name = oneLine(clean(b.name, 120));
  let phone = clean(b.phone, 20).replace(/\D/g, "");
  if (phone.length === 12 && phone.startsWith("91")) phone = phone.slice(2);
  if (phone.length === 11 && phone.startsWith("0")) phone = phone.slice(1);
  const email = oneLine(clean(b.email, 200)).toLowerCase();
  const org = oneLine(clean(b.organisation, 200));
  const booking = oneLine(clean(b.booking, 30)).toUpperCase();
  const category = clean(b.category, 40);
  const message = clean(b.message, 4000);
  const consent = b.consent === "on";

  const errors = {};
  if (!name) errors.name = "Please enter your name.";
  if (phone && !/^[6-9]\d{9}$/.test(phone)) errors.phone = "Enter a 10-digit Indian mobile number.";
  if (email && !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) errors.email = "Enter a valid email address.";
  if (!phone && !email) errors.phone = "Give a mobile number or email so we can reply.";
  if (kind === "complaint") {
    if (!phone) errors.phone = "We need a mobile number to follow up on a complaint.";
    if (!COMPLAINT_CATS[category]) errors.category = "Choose what your complaint is about.";
    if (booking && !/^[A-Z]{2}-\d{3,10}$/.test(booking)) errors.booking = "Booking numbers look like NC-1001.";
  }
  if (kind === "contact" && !CONTACT_TOPICS[category]) errors.category = "Choose a topic.";
  if (kind === "partner" && !org) errors.organisation = "Enter the hospital's name.";
  if (message.length < 10) errors.message = "Tell us a little more (at least 10 characters).";
  if (!consent) errors.consent = "Please agree so we can use these details to reply.";
  if (Object.keys(errors).length) return res.status(422).json({ error: "Please check the highlighted fields.", fields: errors });

  const ip = String(req.headers["x-forwarded-for"] || "").split(",")[0].trim();
  if (ip && limited(ip)) return res.status(429).json({ error: `You've sent several messages in the last hour. Please wait a while, or email ${GRIEVANCE_EMAIL}.` });
  if (!process.env.RESEND_API_KEY) return res.status(503).json({ error: fallback });

  const ref = reference(kind);
  const urgent = kind === "complaint" && category === "safety";
  const catLabel = kind === "complaint" ? COMPLAINT_CATS[category] : kind === "contact" ? CONTACT_TOPICS[category] : "";
  const lines = [
    `${KINDS[kind]} ${ref}${urgent ? "  *** URGENT: SAFETY CONCERN ***" : ""}`,
    `Received: ${istNow()} IST`,
    "",
    `Name: ${name}`,
    `Mobile: ${phone ? "+91 " + phone : "-"}`,
    `Email: ${email || "-"}`,
    ...(org ? [`Hospital: ${org}`] : []),
    ...(catLabel ? [`${kind === "complaint" ? "About" : "Topic"}: ${catLabel}`] : []),
    ...(booking ? [`Booking: ${booking}`] : []),
    "",
    "Message:",
    message,
    ...(kind === "complaint" ? ["", `Grievance policy: acknowledge by ${istNow(24 * 3600_000)}, resolve by ${istNow(15 * 24 * 3600_000)}.`] : []),
    "",
    "Sent from the form on nurcy.com. The sender agreed to be contacted about this message.",
  ];

  const from = process.env.FORM_FROM || DEFAULT_FROM;
  const to = (process.env.FORM_TO || DEFAULT_TO).split(",").map((s) => s.trim()).filter(Boolean);
  const subject = `${urgent ? "[URGENT] " : ""}[${KINDS[kind]}] ${ref} · ${name}`;
  let ok = false;
  try {
    ok = await sendMail({ to, subject, text: lines.join("\n"), replyTo: email || undefined, from });
  } catch {}
  if (!ok) return res.status(502).json({ error: fallback });

  // Copy for the person who complained, once the sender is a verified nurcy.com address.
  if (email && kind === "complaint" && !from.includes("resend.dev")) {
    const ack = [
      `Hello ${name},`, "",
      `We have received your complaint. Your reference is ${ref}.`,
      "We will acknowledge it within 24 hours and aim to resolve it within 15 days.", "",
      "What you told us:", message, "",
      "If someone is unwell right now, please call 112, or 108 for an ambulance.", "",
      "Nurcy Grievance Officer", GRIEVANCE_EMAIL,
    ].join("\n");
    try { await sendMail({ to: [email], subject: `Your Nurcy complaint ${ref}`, text: ack, replyTo: GRIEVANCE_EMAIL, from }); } catch {}
  }
  return res.status(200).json({ ok: true, reference: ref });
};
