// Where the analyser's requests go on this site: its two data sets are files here, refreshed once a day from SEFF's gold
// layer; anything else is SEFF's public API.
const FILES: Record<string, string> = {
  '/api/public/band-plan/index': 'silver/band-plan-index.json',
  '/api/public/band-plan/channel-plans': 'silver/channel-plans.json',
};

export function buildApiUrl(path: string): string {
  return FILES[path] ?? `https://spectrumefficiency.co.nz${path}`;
}
