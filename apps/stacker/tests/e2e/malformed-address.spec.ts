import { test, expect } from '@playwright/test';

test.describe('Malformed addresses', () => {
	for (const path of ['/app/%ff', '/app%', '/%ff']) {
		test(`${path} gets a 400 reply`, async ({ request }) => {
			const res = await request.get(path, { maxRedirects: 0 });
			expect(res.status()).toBe(400);
			expect(await res.text()).toBe('Malformed URI');
			expect(res.headers()['content-type']).toMatch(/^text\/plain/);
			expect(res.headers()['x-content-type-options']).toBe('nosniff');
		});
	}
});
