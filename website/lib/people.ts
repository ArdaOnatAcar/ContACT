// The people on the site. They are invented characters built from MakeHuman parts
// (CC0 1.0, https://static.makehumancommunity.org) — see tools/build_heads.py and tools/build_bodies.py.

export type PersonId = 'deniz' | 'malik' | 'kenji' | 'marco' | 'ada';

export type Person = {
  hair: string; // texture /heads/hair-<hair>.webp
  hairColor: string; // tint multiplied with the hair texture
  brow: string;
  eye: 'brown' | 'grey' | 'green';
  tone: string; // average skin tone, used for hands and legs
  skinGain?: number; // brightness of the skin texture
  hairGain?: number; // brightness of the hair texture
};

export const PEOPLE: Record<PersonId, Person> = {
  deniz: { hair: 'short02', hairColor: '#8a7468', brow: '001', eye: 'brown', tone: '#cb9a7d' },
  malik: { hair: 'afro01', hairColor: '#9a8f8a', brow: '012', eye: 'brown', tone: '#7a5340', skinGain: 2, hairGain: 2.4 },
  kenji: { hair: 'short01', hairColor: '#857f86', brow: '001', eye: 'brown', tone: '#cb9b7d' },
  marco: { hair: 'short04', hairColor: '#a08d80', brow: '008', eye: 'grey', tone: '#cd9b7a' },
  ada: { hair: 'ponytail01', hairColor: '#b89a88', brow: '010', eye: 'green', tone: '#d8ac8f' },
};

/** Who stands for whom: the four team cards, and the roles on the Solutions page. */
export const TEAM: PersonId[] = ['deniz', 'malik', 'marco', 'ada'];
export const ROLE_PERSON: Record<string, PersonId | undefined> = { federation: 'marco', league: 'ada', club: 'malik', broadcaster: 'kenji' };
