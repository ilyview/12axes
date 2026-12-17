import { afterEach, describe, expect, it, vi } from 'vitest';

vi.mock('../utils/settings', () => ({ jokesQueryParam: () => '' }));
vi.mock('../utils/region', () => ({ regionParam: () => '' }));

describe('fetchQuiz', () => {
  afterEach(() => {
    vi.unstubAllGlobals();
    vi.resetModules();
  });

  it('reuses the prefetched quiz instead of asking the server again', async () => {
    const fetchMock = vi.fn(async () => new Response(JSON.stringify({ questions: [{ id: 'q1' }] }), { status: 200 }));
    vi.stubGlobal('fetch', fetchMock);
    const { fetchQuiz, prefetchQuiz } = await import('./quizApi');

    await prefetchQuiz('short');
    const first = await fetchQuiz('short');
    const second = await fetchQuiz('short');

    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(first).toEqual({ questions: [{ id: 'q1' }] });
    // Each caller gets its own copy, so building one quiz never changes the next one.
    expect(first).not.toBe(second);
  });

  it('asks again after a failed prefetch', async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(new Response('boom', { status: 500 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({ questions: [] }), { status: 200 }));
    vi.stubGlobal('fetch', fetchMock);
    const { fetchQuiz, prefetchQuiz } = await import('./quizApi');

    await prefetchQuiz('short');
    await expect(fetchQuiz('short')).resolves.toEqual({ questions: [] });
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });
});
