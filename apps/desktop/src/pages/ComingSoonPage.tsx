type Props = { title: string; blurb: string };

export default function ComingSoonPage({ title, blurb }: Props) {
  return (
    <div>
      <div className="page-header">
        <div>
          <h1>{title}</h1>
          <p>{blurb}</p>
        </div>
        <span className="badge badge-soon">Coming soon</span>
      </div>
      <div className="panel">
        <p className="muted" style={{ margin: 0 }}>
          Phase-1 public release ships PyMetro end-to-end. This module will reuse
          the same Python domain layer behind the Tauri UI.
        </p>
      </div>
    </div>
  );
}
