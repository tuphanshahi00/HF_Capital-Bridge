import { BookLock, FileSearch, Fingerprint, Scale, ShieldCheck, UserCheck } from "lucide-react";
import { Faq } from "../components/Blocks";

const CHECKS = [
  { icon: <Fingerprint size={19} />, t: "Identity", d: "Creators confirm who they are before anything is published." },
  { icon: <UserCheck size={19} />, t: "Beneficiary consent", d: "Authority or consent from the person being helped is stored privately." },
  { icon: <FileSearch size={19} />, t: "Project review", d: "A reviewer reads the story, budget and milestones and can request changes." },
  { icon: <ShieldCheck size={19} />, t: "Publishing", d: "Only approved projects are listed. Editing a public project sends it back to review." },
  { icon: <Scale size={19} />, t: "Money controls", d: "Payouts and refunds need three different staff members, and every movement is recorded in a ledger." },
];

export default function Trust() {
  return (
    <main>
      <header className="container page-top narrow-head">
        <span className="eyebrow">Trust and safety</span>
        <h1 className="display">How we check every idea</h1>
        <p className="lead">Capital Bridge is designed so that no single person, including our own staff, can publish a project or move money alone.</p>
      </header>
      <section className="container section tight"><ol className="timeline-steps">{CHECKS.map((p, i) => <li key={p.t} className="panel"><span className="step-icon">{p.icon}</span><div><span className="step-n">Check {i + 1}</span><h3 className="h3">{p.t}</h3><p className="muted">{p.d}</p></div></li>)}</ol></section>
      <section className="container section two-col">
        <div className="panel aud"><BookLock size={23} /><h2 className="h2">Private by default</h2><p className="muted">Identity and beneficiary documents are stored privately, checked by file signature, and opened only by the creator and assigned reviewers. Shipping details are encrypted at rest.</p></div>
        <div className="panel aud"><Scale size={23} /><h2 className="h2">Clear about status</h2><p className="muted">Payments aren't live yet. Until a licensed provider is connected, no money moves on Capital Bridge, and the site says so wherever contributing would appear.</p></div>
      </section>
      <section className="container section narrow">
        <h2 className="h1" style={{ marginBottom: 20 }}>Frequently asked</h2>
        <Faq list={[
          { q: "How do I report a problem?", a: "Use the report option on any comment, or open a support ticket from your account once signed in." },
          { q: "What if a project isn't what it claimed?", a: "Report it. Editing a public project sends it back to review, and refund requests go through a separate approval chain." },
        ]} />
      </section>
    </main>
  );
}
