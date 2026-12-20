/**
 * Form submission. Set NEXT_PUBLIC_FORM_ENDPOINT (e.g. a Formspree, Basin or
 * your own API URL) to receive submissions. Without it, the form simulates a
 * successful send so the site works as a static demo.
 */
export async function submitForm(kind: 'demo' | 'brief' | 'pilot', data: Record<string, string>) {
  const endpoint = process.env.NEXT_PUBLIC_FORM_ENDPOINT;
  if (!endpoint) {
    await new Promise((r) => setTimeout(r, 700));
    console.info('[contact] form submitted (no endpoint configured)', kind, data);
    return true;
  }
  const res = await fetch(endpoint, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
    body: JSON.stringify({ form: kind, ...data }),
  });
  return res.ok;
}
