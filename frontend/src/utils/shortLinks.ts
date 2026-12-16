import type { Lang } from '../i18n';
import { parseReligion, type Religion } from './religion';
import { parseVectorText, serializeVector, type ResultVector } from './peopleCompare';
import { getRegion, REGION_CODES, type Region } from './region';

/** Origem pública do site: o QR do cartão aponta para ela, não para o endereço de onde a pessoa gerou a imagem. */
export const PUBLIC_ORIGIN = 'https://12axes.vercel.app';

/** Caminho do link curto de resultado: /r?v=70-80-20-… (um valor por eixo, % do polo esquerdo, separados por traço). */
export const SHORT_RESULT_PATH = '/r';

/** Religião em uma letra no link curto (o QR code fica menor). Ortodoxo é "o", sunita "s", xiita "a", "só muçulmano" "i", "só cristão" "n" e "outra religião" "x". */
const RELIGION_CODES: Record<Religion, string> = {
  catholic: 'c',
  protestant: 'p',
  orthodox: 'o',
  judaism: 'j',
  islam: 'i',
  sunni: 's',
  shia: 'a',
  buddhism: 'b',
  hinduism: 'h',
  other: 'x',
  christianity: 'n'
};

/** Aceita o código de uma letra ("c") e o nome inteiro ("catholic"), dos links já espalhados. */
function parseReligionCode(raw: string | null): Religion | null {
  const value = (raw ?? '').trim().toLowerCase();
  const byCode = (Object.keys(RELIGION_CODES) as Religion[]).find((religion) => RELIGION_CODES[religion] === value);
  return byCode ?? parseReligion(value);
}

/** "88.8" ou "70" (sem o ".0"): o menor texto que volta ao mesmo número com uma casa decimal. */
function compact(value: number): string {
  const rounded = Math.round(value * 10) / 10;
  return Number.isInteger(rounded) ? String(rounded) : rounded.toFixed(1);
}

export function shortResultQuery(values: ResultVector, religion: Religion | null, lang: Lang, hatredEgg = false, region: Region | null = getRegion()): string {
  // Eixo desligado fica vazio ("70--20"); sem os eixos novos, sai no formato antigo de 12 valores.
  const parts = [`v=${serializeVector(values, '-', compact)}`];
  if (religion) parts.push(`r=${RELIGION_CODES[religion]}`);
  if (region && region !== 'global') parts.push(`g=${REGION_CODES[region]}`);
  if (lang !== 'pt') parts.push(`l=${lang}`);
  if (hatredEgg) parts.push('e=1');
  return parts.join('&');
}

/** Link curto de um resultado, para o QR code do cartão de compartilhamento. */
export function shortResultUrl(
  values: ResultVector,
  religion: Religion | null,
  lang: Lang,
  hatredEgg = false,
  origin = PUBLIC_ORIGIN
): string {
  return `${origin}${SHORT_RESULT_PATH}?${shortResultQuery(values, religion, lang, hatredEgg)}`;
}

/** Lê /r?v=…&r=…: null quando não traz todos os valores válidos (0 a 100), ou os 12 dos links antigos. */
export function parseShortResult(search: string): { values: ResultVector; religion: Religion | null; egg: boolean } | null {
  const params = new URLSearchParams(search);
  const raw = params.get('v');
  if (!raw) return null;
  const values = parseVectorText(raw, /[-,]/);
  if (!values) return null;
  return {
    values,
    religion: parseReligionCode(params.get('r') ?? params.get('religion')),
    egg: params.get('e') === '1' || params.get('egg') === 'hatred'
  };
}

/**
 * Link da comparação entre duas pessoas para o QR code: igual ao /compare/people de sempre, mas com as vírgulas
 * dos vetores sem codificar (cada "%2C" a menos deixa o QR menor) e os valores arredondados para inteiros.
 */
export function compactCompareUrl(
  names: [string, string],
  values: [ResultVector, ResultVector],
  religions: [string | null, string | null],
  lang: Lang,
  origin = PUBLIC_ORIGIN
): string {
  // Inteiros: meio ponto a menos de precisão no QR, em troca de um link bem mais curto (e um QR mais fácil de ler).
  const list = (items: ResultVector): string => serializeVector(items, ',', (value) => String(Math.round(value)));
  const parts = [
    `an=${encodeURIComponent(names[0])}`,
    `a=${list(values[0])}`,
    ...(religions[0] ? [`ra=${religions[0]}`] : []),
    `bn=${encodeURIComponent(names[1])}`,
    `b=${list(values[1])}`,
    ...(religions[1] ? [`rb=${religions[1]}`] : []),
    ...(lang !== 'pt' ? [`lang=${lang}`] : [])
  ];
  return `${origin}/compare/people?${parts.join('&')}`;
}
