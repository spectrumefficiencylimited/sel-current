// The Spectrum Assignment Analyser as a page of its own: SEFF's band plan analyser (seff-frontend src/pages/band-plan),
// unchanged, reading this site's daily files instead of SEFF's API. Built by scripts/build-analyser.sh.
import { createRoot } from 'react-dom/client';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import '@/index.css';
import BandPlanAnalyser from '@/pages/band-plan/BandPlanAnalyser';

const client = new QueryClient({ defaultOptions: { queries: { refetchOnWindowFocus: false, retry: 1 } } });

createRoot(document.getElementById('root')!).render(
  <QueryClientProvider client={client}>
    <MemoryRouter>
      <div className="flex min-h-screen flex-col bg-slate-950">
        <header className="flex flex-wrap items-center gap-x-4 gap-y-1 px-3 pt-2 text-sm text-slate-300">
          <h1 className="text-base font-semibold text-white">Spectrum Assignment Analyser</h1>
          <span className="text-purple-300">Spectrum Efficiency current</span>
          <span className="flex-1" />
          <a className="inline-flex min-h-[44px] items-center underline" href="index.html">Download the register</a>
        </header>
        <main className="flex-1"><BandPlanAnalyser /></main>
      </div>
    </MemoryRouter>
  </QueryClientProvider>,
);
