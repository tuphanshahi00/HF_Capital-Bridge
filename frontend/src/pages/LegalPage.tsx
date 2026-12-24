import { motion } from "framer-motion";
import { ArrowRight, ChevronRight, Mail, Printer, Send } from "lucide-react";
import { FormEvent, useEffect, useState } from "react";
import { LEGAL, LEGAL_BY_SLUG } from "../content/legal";
import { SITE } from "../config/site";
import { Link } from "../lib/router";
import { Reveal } from "../motion/primitives";

function useActive(ids: string[]) {
  const [active, setActive] = useState(ids[0]);
  useEffect(() => {
    const io = new IntersectionObserver((es) => { const v = es.filter((e) => e.isIntersecting).sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top)[0]; if (v) setActive(v.target.id); }, { rootMargin: "-120px 0px -65% 0px" });
    ids.forEach((id) => { const el = document.getElementById(id); if (el) io.observe(el); });
    return () => io.disconnect();
  }, [ids.join("|")]); // eslint-disable-line react-hooks/exhaustive-deps
  return active;
}

function ContactForm() {
  const [f, setF] = useState({ name: "", email: "", topic: "General question", message: "" });
  const [sent, setSent] = useState(false);
  const set = (k: keyof typeof f) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value });
  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (!SITE.supportEmail) return;
    const body = `${f.message}\n\n— ${f.name} (${f.email})`;
    window.location.href = `mailto:${SITE.supportEmail}?subject=${encodeURIComponent(`[${f.topic}] Capital Bridge`)}&body=${encodeURIComponent(body)}`;
    setSent(true);
  };
  return (
    <form className="contact-form" onSubmit={submit}>
      <div className="two"><label className="field"><input required placeholder=" " value={f.name} onChange={set("name")} /><span>Your name</span></label>
        <label className="field"><input required type="email" placeholder=" " value={f.email} onChange={set("email")} /><span>Email address</span></label></div>
      <label className="field select"><select value={f.topic} onChange={set("topic")}><option>General question</option><option>Project review</option><option>Refund or order</option><option>Report a problem</option><option>Privacy request</option></select><span>Topic</span></label>
      <label className="field area"><textarea required rows={5} placeholder=" " value={f.message} onChange={set("message")} /><span>How can we help?</span></label>
      {!SITE.supportEmail && <p className="notice">This form can't send messages yet because no support inbox is connected.</p>}
      <button className="btn btn-primary btn-lg" disabled={!SITE.supportEmail}>{sent ? "Opening your email app…" : "Send message"} <Send size={14} /></button>
    </form>
  );
}

export default function LegalPage({ slug }: { slug: string }) {
  const isContact = slug === "contact";
  const doc = LEGAL_BY_SLUG[slug];
  const sections = doc?.sections ?? [];
  const active = useActive(sections.map((s) => s.id));
  useEffect(() => { window.scrollTo({ top: 0 }); }, [slug]);
  const title = isContact ? "Contact us" : doc?.title;
  const summary = isContact ? "Questions, feedback or a problem to report? We read every message." : doc?.summary;
  return (
    <main className="legal">
      <header className="legal-head">
        <i className="aurora a1" /><i className="aurora a2" />
        <div className="container">
          <nav className="crumbs" aria-label="Breadcrumb"><Link to="/">Home</Link><ChevronRight size={12} /><span>{isContact ? "Contact" : "Legal"}</span><ChevronRight size={12} /><b>{title}</b></nav>
          <motion.h1 initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.6 }}>{title}</motion.h1>
          <motion.p initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.15 }}>{summary}</motion.p>
          {!isContact && <div className="legal-meta"><span>Last updated {SITE.legalUpdated}</span><button onClick={() => window.print()}><Printer size={12} /> Print</button></div>}
        </div>
      </header>

      <div className="container legal-body">
        {isContact ? (
          <div className="contact-grid">
            <Reveal><ContactForm /></Reveal>
            <Reveal delay={0.1} className="contact-side">
              <div className="panel"><Mail size={18} /><h3>Email</h3><p className="muted">{SITE.supportEmail ? <a className="link-arrow" href={`mailto:${SITE.supportEmail}`}>{SITE.supportEmail}</a> : "Our support email will appear here once it is connected."}</p></div>
              <div className="panel"><h3>Already have an account?</h3><p className="muted">Signed-in users can follow up on orders and refund requests from their dashboard.</p><Link to="/dashboard" className="link-arrow">Open dashboard <ArrowRight size={12} /></Link></div>
              <div className="panel"><h3>Before you write</h3><p className="muted">Many answers are on <Link to="/how-it-works" className="link-arrow">How it works</Link> and <Link to="/trust" className="link-arrow">Trust and safety</Link>.</p></div>
            </Reveal>
          </div>
        ) : (
          <>
            <aside className="legal-toc" aria-label="On this page"><b>On this page</b>
              {sections.map((s, i) => <a key={s.id} href={`/p/${slug}`} onClick={(e) => { e.preventDefault(); document.getElementById(s.id)?.scrollIntoView({ behavior: "smooth", block: "start" }); }} className={active === s.id ? "on" : ""}><span>{String(i + 1).padStart(2, "0")}</span>{s.h}</a>)}
            </aside>
            <article className="legal-doc">
              {sections.map((s, i) => (
                <Reveal key={s.id} className="legal-sec"><section id={s.id}>
                  <h2><span>{i + 1}</span>{s.h}</h2>
                  {s.p?.map((t, k) => <p key={k}>{t}</p>)}
                  {s.list && <ul>{s.list.map((t, k) => <li key={k}>{t}</li>)}</ul>}
                </section></Reveal>
              ))}
              {SITE.legalIsDraft && <p className="legal-draft">This document is a working draft and should be reviewed by a qualified lawyer before launch.</p>}
            </article>
          </>
        )}
      </div>

      <section className="container legal-more">
        <h2>More from Capital Bridge</h2>
        <div className="legal-cards">
          {[...LEGAL.filter((d) => d.slug !== slug)].map((d) => <Link key={d.slug} to={`/p/${d.slug}`} className="legal-card"><b>{d.title}</b><span>{d.summary}</span><ArrowRight size={14} /></Link>)}
          {slug !== "contact" && <Link to="/p/contact" className="legal-card"><b>Contact us</b><span>Questions, feedback or a problem to report.</span><ArrowRight size={14} /></Link>}
        </div>
      </section>
    </main>
  );
}
