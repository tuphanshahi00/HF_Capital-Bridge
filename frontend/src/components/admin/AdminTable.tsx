import { RefreshCw, Search } from "lucide-react";
import { ReactNode, useEffect, useState } from "react";
import { ApiError, get } from "../../lib/api";
import { useLoad } from "../../lib/useLoad";

export type Row = Record<string, unknown>;
export type Col = [key: string, label: string, render?: (v: unknown, row: Row) => ReactNode];
type Page = { results: Row[]; count: number; page: number; pages: number };

export const PAGE_SIZE = 25;
export const listPath = (base: string, search = "", status = "", page = 1) =>
  `${base}?${new URLSearchParams({ page: String(page), page_size: String(PAGE_SIZE), ...(search ? { search } : {}), ...(status ? { status } : {}) })}`;

export function AdminTable({ base, cols, empty, statuses, initialStatus = "", actions, version = 0 }: {
  base: string; cols: Col[]; empty: string; statuses?: string[]; initialStatus?: string;
  actions?: (row: Row) => ReactNode; version?: number;
}) {
  const [text, setText] = useState("");
  const [query, setQuery] = useState({ search: "", status: initialStatus, page: 1 });
  useEffect(() => {
    const t = setTimeout(() => setQuery((q) => (q.search === text.trim() ? q : { ...q, search: text.trim(), page: 1 })), 250);
    return () => clearTimeout(t);
  }, [text]);
  // An explicitly empty status means "all"; the reports endpoint otherwise defaults to open only.
  let path = listPath(base, query.search, query.status, query.page);
  if (initialStatus && !query.status) path += "&status=";
  const { data, loading, error, reload } = useLoad(() => get<Page>(path), [path, version], `admin:${path}`);
  const rows = data?.results || [];
  return (
    <div className="stack">
      <div className="adm-bar">
        <label className="adm-search"><Search size={15} /><input value={text} onChange={(e) => setText(e.target.value)} placeholder="Search" aria-label="Search this list" /></label>
        {statuses && <select className="plain-input" aria-label="Filter by status" value={query.status} onChange={(e) => setQuery({ ...query, status: e.target.value, page: 1 })}><option value="">All statuses</option>{statuses.map((s) => <option key={s} value={s}>{s.replace(/_/g, " ")}</option>)}</select>}
        <button type="button" className="btn btn-sm" onClick={reload}><RefreshCw size={14} /> Refresh</button>
      </div>
      {error && <div className="notice err">{error instanceof ApiError && error.status === 403 ? "Your role doesn't include this section." : error.message}</div>}
      {loading && !data && <div className="table-card adm-ghost" aria-label="Loading">{Array.from({ length: 7 }, (_, i) => <div key={i} className="skeleton" />)}</div>}
      {data && !rows.length && <div className="panel empty"><p className="muted">{query.search || query.status ? "Nothing matches this search or filter." : empty}</p></div>}
      {rows.length > 0 && (
        <div className="table-card adm-scroll"><table>
          <thead><tr>{cols.map(([k, l]) => <th key={k}>{l}</th>)}{actions && <th>Actions</th>}</tr></thead>
          <tbody>{rows.map((r, i) => <tr key={String(r.id ?? i)}>{cols.map(([k, , render]) => <td key={k}>{render ? render(r[k], r) : String(r[k] || "–")}</td>)}{actions && <td>{actions(r)}</td>}</tr>)}</tbody>
        </table></div>
      )}
      {data && data.count > 0 && (
        <div className="adm-pager">
          <span>{(data.page - 1) * PAGE_SIZE + 1}–{(data.page - 1) * PAGE_SIZE + rows.length} of {data.count}</span>
          <button type="button" className="btn btn-sm" disabled={data.page <= 1} onClick={() => setQuery({ ...query, page: data.page - 1 })}>Previous</button>
          <button type="button" className="btn btn-sm" disabled={data.page >= data.pages} onClick={() => setQuery({ ...query, page: data.page + 1 })}>Next</button>
        </div>
      )}
    </div>
  );
}
