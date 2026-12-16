export function Footer() {
  return (
    <footer className="mt-16 border-t border-slate-200 bg-white">
      <div className="mx-auto flex max-w-6xl flex-col gap-2 px-4 py-6 text-xs text-slate-600 sm:flex-row sm:items-center sm:justify-between sm:px-6">
        <p>
          Data source:{" "}
          <a
            href="https://www.football-data.co.uk/englandm.php"
            target="_blank"
            rel="noreferrer"
            className="font-medium text-slate-800 underline underline-offset-2 hover:text-teal-700"
          >
            Football-Data.co.uk
          </a>{" "}
          (2005/06–2025/26 Premier League E0).
        </p>
        <p className="font-medium text-slate-700">
          Educational statistical analysis only — not betting advice, tips, or staking guidance.
        </p>
      </div>
    </footer>
  );
}
