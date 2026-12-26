import { describe, expect, it, vi } from 'vitest';
import type { Handle, RequestEvent } from '@sveltejs/kit';

const { createSupabaseServerClient } = vi.hoisted(() => ({
	createSupabaseServerClient: vi.fn()
}));
vi.mock('$lib/server/supabase', () => ({ createSupabaseServerClient }));

// SvelteKit's own `sequence` only works while it is handling a request. This one calls
// the hooks in the same order; tests/e2e/malformed-address.spec.ts covers the real one.
vi.mock('@sveltejs/kit/hooks', () => ({
	sequence:
		(...hooks: Handle[]): Handle =>
		({ event, resolve }) =>
			hooks.reduceRight<typeof resolve>(
				(next, hook) => (e) => hook({ event: e, resolve: next }),
				resolve
			)(event)
}));

import { handle } from './hooks.server';

async function visit(path: string, { signedIn = false } = {}) {
	const user = signedIn ? { id: '00000000-0000-0000-0000-000000000001' } : null;
	createSupabaseServerClient.mockReset().mockReturnValue({
		auth: {
			getSession: async () => ({ data: { session: user && { user } } }),
			getUser: async () => ({ data: { user }, error: null })
		}
	});
	const event = { url: new URL(path, 'http://localhost'), locals: {} } as unknown as RequestEvent;
	return handle({ event, resolve: async () => new Response('page') });
}

describe('an address with invalid percent-encoding', () => {
	it.each(['/app/%ff', '/app/%', '/app%', '/%ff', '/login/%E4%A'])(
		'gets a 400 reply: %s',
		async (path) => {
			const response = await visit(path);
			expect(response.status).toBe(400);
			expect(await response.text()).toBe('Malformed URI');
			expect(response.headers.get('content-type')).toMatch(/^text\/plain/);
			expect(response.headers.get('x-content-type-options')).toBe('nosniff');
			expect(createSupabaseServerClient).not.toHaveBeenCalled();
		}
	);

	it('gets a 400 reply when signed in', async () => {
		expect((await visit('/app/%ff', { signedIn: true })).status).toBe(400);
	});
});

describe('a valid address', () => {
	it.each(['/', '/login', '/caf%C3%A9', '/100%25', '/%25ff', '/login?next=%ff'])(
		'is served: %s',
		async (path) => {
			const response = await visit(path);
			expect(response.status).toBe(200);
			expect(response.headers.get('x-content-type-options')).toBe('nosniff');
		}
	);

	it.each(['/app', '/app/caf%C3%A9', '/app/%25ff'])(
		'under /app redirects to sign-in when signed out: %s',
		async (path) => {
			await expect(visit(path)).rejects.toMatchObject({ status: 303, location: '/login' });
		}
	);

	it('under /app is served when signed in', async () => {
		expect((await visit('/app', { signedIn: true })).status).toBe(200);
	});
});
