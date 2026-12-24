import { Banknote, Flag, Megaphone, PenLine, ShieldCheck } from "lucide-react";
import { Faq } from "../components/Blocks";
import { Link } from "../lib/router";

const STEPS = [
  { icon: <PenLine size={19} />, t: "Write the plan", d: "Creators set a goal, a budget breakdown and milestones, add a cover image, and explain who benefits and why." },
  { icon: <ShieldCheck size={19} />, t: "Get reviewed", d: "A reviewer checks the creator's identity, the beneficiary's consent and the project itself. They can ask for changes before anything goes public." },
  { icon: <Megaphone size={19} />, t: "Go public", d: "Approved projects appear on the Browse page. People can follow them, ask questions and read updates." },
  { icon: <Banknote size={19} />, t: "Back or pre-order", d: "When online payments open, backers can support a project or reserve a product. Every payout and refund needs three different staff members." },
  { icon: <Flag size={19} />, t: "Report back", d: "Creators post updates and deliver rewards. Backers can see what changed and track their pre-orders from their dashboard." },
];

export default function HowItWorks() {
  return (
    <main>
      <header className="container page-top narrow-head">
        <span className="eyebrow">How it works</span>
        <h1 className="display">From a plan to a funded project</h1>
        <p className="lead">Five steps. Nothing moves forward until someone has checked it.</p>
      </header>
      <section className="container section tight">
        <ol className="timeline-steps">{STEPS.map((s, i) => <li key={s.t} className="panel"><span className="step-icon">{s.icon}</span><div><span className="step-n">Step {i + 1}</span><h3 className="h3">{s.t}</h3><p className="muted">{s.d}</p></div></li>)}</ol>
      </section>
      <section className="container section two-col">
        <div className="panel aud"><h2 className="h2">For creators</h2><ul className="ticks"><li>Free to draft and submit</li><li>Review feedback in plain language</li><li>Post public updates for your followers</li><li>Manage reward orders in one place</li></ul><Link to="/dashboard/ideas/new" className="btn btn-primary">Start a project</Link></div>
        <div className="panel aud"><h2 className="h2">For backers</h2><ul className="ticks"><li>See the budget and milestones first</li><li>Follow projects and get notified</li><li>Ask the creator questions in public</li><li>Track pre-orders from your dashboard</li></ul><Link to="/discover" className="btn">Browse projects</Link></div>
      </section>
      <section className="container section narrow">
        <h2 className="h1" style={{ marginBottom: 20 }}>Common questions</h2>
        <Faq list={[
          { q: "Can I back a project today?", a: "Not yet. Payment providers for Nepal are still being verified, so contributing is closed. Starting projects, review, following and updates all work." },
          { q: "What does a reviewer check?", a: "The creator's identity, the beneficiary's authority or consent, and the project's story, budget and milestones." },
          { q: "Who can see my documents?", a: "Evidence documents are private. They're limited to the project's creator and assigned reviewers." },
          { q: "What if a project doesn't reach its goal?", a: "Contribution rules aren't live yet. When they are, refunds will need a requester, a reviewer and a processor." },
        ]} />
      </section>
    </main>
  );
}
