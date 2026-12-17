import { BackendStatus } from "../components/backend-status";

export default function Home() {
  return (
    <main className="mx-auto max-w-4xl px-6 pb-16 pt-20 sm:px-10 sm:pt-32">
      <section className="border-t-2 border-emerald-800 pt-8">
        <h1 className="text-4xl font-semibold tracking-tight sm:text-6xl">
          ResearchGraph
        </h1>
        <p className="mt-4 text-xl text-stone-700">
          Discover Research. Connect Knowledge.
        </p>
        <p className="mt-3 max-w-xl text-base leading-relaxed text-stone-600">
          A multilingual framework for discovering computer science literature
          and exploring relationships between papers.
        </p>
        <div className="mt-10">
          <BackendStatus />
        </div>
      </section>
    </main>
  );
}
