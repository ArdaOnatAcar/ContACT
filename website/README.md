# Contact — marketing website

Website for **Contact**, a decision-support system for football referees.
Next.js 14 (App Router) · Tailwind CSS · React Three Fiber + drei · GSAP ScrollTrigger.

## Run it

```bash
npm install
npm run dev        # http://localhost:3000
npm run build      # static site in /out
npm start          # serve /out locally
```

`npm run build` produces a fully static site in `out/` (`output: 'export'`), so it can be
hosted on Vercel, Netlify, GitHub Pages, Cloudflare Pages or any static host.

## Pages

| Route | Page |
| --- | --- |
| `/` | Home — pinned scroll story (hero → incident → face analysis → two scenarios → referee) |
| `/how-it-works/` | Camera layout map, pinned Capture → Detect → Read → Signal steps, incident scrubber |
| `/technology/` | Exploded system view, "signals we read / what we never do", accuracy placeholder, reaction library |
| `/solutions/` | Tabs per buyer (character changes outfit), sport switcher |
| `/pilot/` | Pilot steps, shadow-mode explainer, case-study placeholders, application form |
| `/pricing/` | Plans (no prices — "Get a quote"), plan estimator that pre-fills the demo form, comparison table |
| `/trust/` | Data journey, principles, compliance brief PDF |
| `/about/` | Team as 3D characters (hover for photo), advisors |
| `/contact/` | Demo request form with whistle + green-card success state |

## Where things live

- **All copy:** `content/en.ts` and `content/tr.ts` (EN/TR switch in the footer). Shared
  placeholder values (data-retention hours, pilot season, email, LinkedIn URL) are in
  `SETTINGS` at the top of `content/en.ts` — confirm them before launch.
- **3D:** `components/three/`. One WebGL canvas for the whole site (`GlobalCanvas.tsx`);
  each 3D block is a drei `<View>`. `RealHead.tsx` has the realistic heads (expressions, eyes,
  blinking, tracking dots) and `RealBody.tsx` the players and officials (kits, poses, running).
- **People:** `lib/people.ts` (who appears where, hair, eyes, skin). They are invented characters
  built from [MakeHuman](https://static.makehumancommunity.org) parts (CC0 1.0), not real persons.
  Models are in `public/heads/`, built by `tools/build_heads.py` and `tools/build_bodies.py`;
  the pictures for phones are in `public/faces/`.
- **Expressions:** `lib/expressions.ts` (presets, the 0–4 s sample incident and its risk score).
- **Camera layout:** `lib/cameras.ts` (positions, aim and coverage of all 7 cameras).
- **Home scroll story timing:** `STORY` in `components/three/HomeScene.tsx`.
- **PDF briefs:** `public/briefs/`.
- **Team photos:** put files in `public/team/` and list them in `PHOTOS` in `components/pages/AboutPage.tsx`.

## Forms

Forms work without a backend (they show the success state). To receive submissions, set
`NEXT_PUBLIC_FORM_ENDPOINT` (e.g. a Formspree / Basin URL or your own API) in `.env.local`
or in your host's environment variables. The JSON body includes `form: "demo" | "pilot" | "brief"`.

## Mobile and accessibility

On screens under 768 px, with `prefers-reduced-motion`, or without WebGL, no 3D is loaded:
the site switches to light picture versions of the scenes (`?lite=1` / `?lite=0` forces either mode
for testing). Forms have labels and error messages; colours meet contrast on the dark background.
