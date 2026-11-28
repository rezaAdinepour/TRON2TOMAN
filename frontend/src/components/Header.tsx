import "./Header.css";

export function Header({ version }: { version?: string }) {
  return (
    <header className="header">
      <div className="brand">
        <img src="/favicon.svg" alt="" width={40} height={40} />
        <div>
          <h1>
            TRON<span>2</span>TOMAN
          </h1>
          <p>Send pounds home, down to the last Toman.</p>
        </div>
      </div>
      <div className="header__route" aria-label="Route: GBP to TRX to Toman">
        <span>GBP</span>
        <i />
        <span className="is-tron">TRX</span>
        <i />
        <span>Toman</span>
        {version && <small>v{version}</small>}
      </div>
    </header>
  );
}
