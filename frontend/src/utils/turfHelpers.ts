import * as turf from '@turf/turf';

export function buildLocalCorridorBuffer(lineGeojson: any, widthMeters: number) {
  if (!lineGeojson) return null;
  try {
    const halfKm = Math.max(widthMeters / 2000, 0.005);
    return turf.buffer(lineGeojson, halfKm, { units: 'kilometers' });
  } catch {
    return null;
  }
}

export function calculatePolylineKm(latLngPoints: [number, number][]): number {
  if (latLngPoints.length < 2) return 0;
  const line = turf.lineString(latLngPoints.map(([lat, lng]) => [lng, lat]));
  return Number(turf.length(line, { units: 'kilometers' }).toFixed(3));
}