import { Link } from "../lib/router";
import { motion } from "framer-motion";
import { ArrowUpRight, Compass, Eye, FileCheck2, Heart, Layers, Lock, Plus, ShieldCheck, Sparkles, Users } from "lucide-react";
import { ReactNode, useState } from "react";
import { mediaUrl } from "../lib/api";
import { Block } from "../lib/cms";
import { Counter, Reveal, SplitText } from "../motion/primitives";

const ICONS: Record<string, ReactNode> = {
  shield: <ShieldCheck />, heart: <Heart />, users: <Users />, lock: <Lock />, eye: <Eye />, file: <FileCheck2 />, spark: <Sparkles />, layers: <Layers />, compass: <Compass />,
};
const s = (v: unknown) => (typeof v === "string" ? v : "");
const items = (v: unknown): Record<string, string>[] => (Array.isArray(v) ? (v as Record<string, string>[]) : []);

/** Links from the CMS are validated server-side to be internal paths, #/paths or https URLs. */
export function Href({ href, className, children }: { href: string; className?: string; children: ReactNode }) {
  const external = /^https:\/\//.test(href);
  if (external) return <a className={className} href={href} target="_blank" rel="noopener noreferrer">{children}</a>;
  const path = href.startsWith("#/") ? href.slice(1) : href;
  return <Link className={className} to={path.startsWith("/") && !path.startsWith("//") ? path : "/"}>{children}</Link>;
}

/** Minimal, safe formatting: paragraphs, **bold**, *italic*, `- ` lists, `## ` headings. No HTML is ever interpreted. */
export function RichText({ text }: { text: string }) {
  const inline = (line: string, key: string): ReactNode[] =>
    line.split(/(\*\*[^*]+\*\*|\*[^*]+\*)/g).map((part, i) =>
      part.startsWith("**") && part.endsWith("**") && part.length > 4 ? <strong key={`${key}${i}`}>{part.slice(2, -2)}</strong>
        : part.startsWith("*") && part.endsWith("*") && part.length > 2 ? <em key={`${key}${i}`}>{part.slice(1, -1)}</em> : part);
  const blocks = text.replace(/\r\n/g, "\n").split(/\n{2,}/);
  return (
    <div className="rich">
      {blocks.map((block, i) => {
        const lines = block.split("\n");
        if (lines.every((l) => /^\s*[-*] /.test(l))) return <ul key={i}>{lines.map((l, j) => <li key={j}>{inline(l.replace(/^\s*[-*] /, ""), `${i}-${j}`)}</li>)}</ul>;
        if (block.startsWith("## ")) return <h3 key={i}>{inline(block.slice(3), `${i}`)}</h3>;
        if (block.startsWith("# ")) return <h2 key={i}>{inline(block.slice(2), `${i}`)}</h2>;
        if (block.startsWith("> ")) return <blockquote key={i}>{inline(block.replace(/^> ?/gm, ""), `${i}`)}</blockquote>;
        return <p key={i}>{lines.flatMap((l, j) => [...inline(l, `${i}-${j}`), j < lines.length - 1 ? <br key={`b${i}${j}`} /> : null])}</p>;
      })}
    </div>
  );
}

function Faq({ list }: { list: Record<string, string>[] }) {
  const [open, setOpen] = useState<number | null>(0);
  return (
    <div className="faq">
      {list.map((it, i) => (
        <div key={i} className={`faq-item ${open === i ? "open" : ""}`}>
          <button onClick={() => setOpen(open === i ? null : i)} aria-expanded={open === i}><span>{it.q}</span><Plus size={19} /></button>
          <motion.div initial={false} animate={{ height: open === i ? "auto" : 0, opacity: open === i ? 1 : 0 }} transition={{ duration: 0.4, ease: [0.22, 1, 0.36, 1] }} style={{ overflow: "hidden" }}>
            <p className="muted">{it.a}</p>
          </motion.div>
        </div>
      ))}
    </div>
  );
}
export { Faq };

export function BlockView({ block }: { block: Block }) {
  switch (block.type) {
    case "hero":
      return (
        <section className="blk blk-hero container">
          {s(block.eyebrow) && <Reveal><span className="eyebrow">{s(block.eyebrow)}</span></Reveal>}
          <SplitText as="h2" className="display" text={s(block.title) || "Untitled"} />
          {s(block.subtitle) && <Reveal delay={0.2}><p className="lead">{s(block.subtitle)}</p></Reveal>}
          {s(block.cta_label) && s(block.cta_href) && <Reveal delay={0.3}><Href href={s(block.cta_href)} className="btn btn-primary btn-lg">{s(block.cta_label)} <ArrowUpRight size={16} /></Href></Reveal>}
          {s(block.media_id) && <Reveal delay={0.2}><img className="blk-img" src={mediaUrl(`/api/v1/cms/media/${s(block.media_id)}/file/`)} alt="" /></Reveal>}
        </section>
      );
    case "text":
      return (
        <section className="blk blk-text container">
          {s(block.heading) && <Reveal><h2 className="h2">{s(block.heading)}</h2></Reveal>}
          <Reveal delay={0.1}><RichText text={s(block.body)} /></Reveal>
        </section>
      );
    case "stats":
      return (
        <section className="blk container">
          {s(block.heading) && <Reveal><h2 className="h2">{s(block.heading)}</h2></Reveal>}
          <div className="stat-grid">
            {items(block.items).map((it, i) => {
              const m = /^([^\d-]*)(-?[\d,.]+)(.*)$/.exec(it.value || "");
              return (
                <Reveal key={i} delay={i * 0.08} className="stat">
                  <b className="stat-num">{m ? <Counter prefix={m[1]} suffix={m[3]} value={parseFloat(m[2].replace(/,/g, ""))} decimals={m[2].includes(".") ? 1 : 0} /> : it.value}</b>
                  <span className="muted">{it.label}</span>
                </Reveal>
              );
            })}
          </div>
        </section>
      );
    case "features":
      return (
        <section className="blk container">
          {s(block.heading) && <Reveal><h2 className="h2">{s(block.heading)}</h2></Reveal>}
          <div className="feature-grid">
            {items(block.items).map((it, i) => (
              <Reveal key={i} delay={i * 0.07} className="feature panel">
                <span className="feature-icon">{ICONS[it.icon] || <Sparkles />}</span>
                <h3 className="h3">{it.title}</h3><p className="muted">{it.text}</p>
              </Reveal>
            ))}
          </div>
        </section>
      );
    case "quote":
      return (
        <section className="blk container">
          <Reveal className="quote"><p>“{s(block.text)}”</p><footer><b>{s(block.author)}</b> <span className="muted">{s(block.role)}</span></footer></Reveal>
        </section>
      );
    case "cta":
      return (
        <section className="blk container">
          <Reveal className="cta-card">
            <div className="aurora"><i /><i /><i /></div>
            <h2 className="h1">{s(block.title)}</h2>
            {s(block.text) && <p className="lead">{s(block.text)}</p>}
            {s(block.href) && <Href href={s(block.href)} className="btn btn-primary btn-lg">{s(block.label) || "Continue"} <ArrowUpRight size={16} /></Href>}
          </Reveal>
        </section>
      );
    case "faq":
      return (
        <section className="blk container narrow">
          {s(block.heading) && <Reveal><h2 className="h2">{s(block.heading)}</h2></Reveal>}
          <Faq list={items(block.items)} />
        </section>
      );
    case "image":
      return s(block.media_id) ? (
        <figure className="blk container"><Reveal><img className="blk-img" src={mediaUrl(`/api/v1/cms/media/${s(block.media_id)}/file/`)} alt={s(block.caption)} /></Reveal>{s(block.caption) && <figcaption className="muted mono">{s(block.caption)}</figcaption>}</figure>
      ) : null;
    default:
      return null;
  }
}

export function Blocks({ blocks }: { blocks: Block[] }) {
  return <>{blocks.map((b, i) => <BlockView key={b.id || i} block={b} />)}</>;
}
    