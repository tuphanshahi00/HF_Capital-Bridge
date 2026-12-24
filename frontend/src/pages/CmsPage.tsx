import { Link } from "../lib/router";
import { useLoad } from "../lib/useLoad";
import { publicPage } from "../lib/cms";
import { Blocks } from "../components/Blocks";
import { LEGAL_BY_SLUG } from "../content/legal";
import LegalPage from "./LegalPage";

export default function CmsPage({ slug }: { slug: string }) {
  if (LEGAL_BY_SLUG[slug] || slug === "contact") return <LegalPage slug={slug} />;
  return <CmsRemote slug={slug} />;
}

function CmsRemote({ slug }: { slug: string }) {
  const { data, error, loading } = useLoad(() => publicPage(slug), [slug]);
  if (loading) return <main className="container section page-top"><div className="skeleton" style={{ height: 320 }} /></main>;
  if (error || !data) {
    return (
      <main className="container section center-page">
        <span className="eyebrow">Not published</span>
        <h1 className="h1">This page isn't available.</h1>
        <p className="lead">It may still be a draft, or it has moved.</p>
        <Link className="btn btn-primary" to="/">Back to home</Link>
      </main>
    );
  }
  return <main className="page-top cms-page"><Blocks blocks={data.blocks} /></main>;
}
