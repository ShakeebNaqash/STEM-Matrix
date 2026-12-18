import { afterEach, describe, expect, it } from "vitest";
import { adaptBooks, adaptChatMessage, adaptSource } from "@/lib/server/adapters";
import { isLive } from "@/lib/server/backend";
import type { SseMessage } from "@/lib/sse";

const savedRoutes = process.env.BACKEND_LIVE_ROUTES;

afterEach(() => {
  if (savedRoutes === undefined) delete process.env.BACKEND_LIVE_ROUTES;
  else process.env.BACKEND_LIVE_ROUTES = savedRoutes;
});

describe("live chat events", () => {
  it("keeps a textbook citation when the chunk has no page", () => {
    const event = adaptChatMessage(message("segment", {
      id: "seg-1",
      text: "The vertical asymptote is the line x = a [1].",
      source_type: "textbook",
      citations: [
        {
          book: "Calculus Volume 1",
          chapter: "Limits",
          section: "2.2",
          page: null,
          chunk_id: "33aee808f54ab566",
        },
      ],
    }));
    expect(event).toEqual({
      event: "segment",
      data: {
        id: "seg-1",
        text: "The vertical asymptote is the line x = a [1].",
        sourceType: "textbook",
        citations: [
          {
            book: "Calculus Volume 1",
            chapter: "Limits",
            section: "2.2",
            page: null,
            chunkId: "33aee808f54ab566",
          },
        ],
      },
    });
  });

  it("keeps the model answer, the solver answer, and the repair note", () => {
    const event = adaptChatMessage(message("attempt", {
      attempt: 1,
      matched: false,
      model_answer: "4",
      solver_answer: "6.0",
      feedback: "Your answer did not match the deterministic solver result (6.0).",
      solver: "physics_force",
      params: { mass: "2 kg", acceleration: "3 m/s^2" },
    }));
    expect(event).toEqual({
      event: "attempt",
      data: {
        attempt: 1,
        match: false,
        modelAnswer: "4",
        solverAnswer: "6.0",
        feedback: "Your answer did not match the deterministic solver result (6.0).",
        solver: "physics_force",
        params: { mass: "2 kg", acceleration: "3 m/s^2" },
      },
    });
  });

  it("maps a verified solver result", () => {
    const event = adaptChatMessage(message("solver_result", {
      status: "verified",
      solver_result: {
        solver: "physics_force",
        result: 6,
        numeric_result: 6,
        details: { formula: "F=m*a", unit: "N" },
        verification: { message: "Formula evaluated; input assumptions must hold" },
      },
    }));
    expect(event?.event).toBe("solver_result");
    if (event?.event !== "solver_result") return;
    expect(event.data.status).toBe("verified");
    expect(event.data.solver).toBe("physics_force");
    expect(event.data.display).toEqual({ kind: "number", value: "6", unit: "N" });
    expect(event.data.trace?.title).toBe("Force (F = ma)");
  });
});

describe("live sources", () => {
  it("maps a mathematics chunk with no page", () => {
    expect(adaptSource({
      chunk_id: "33aee808f54ab566",
      book: "Calculus Volume 1",
      book_id: "openstax-calculus-volume-1",
      subject: "mathematics",
      chapter: "Limits",
      section: "2.2",
      section_title: "The Limit Laws",
      page: null,
      text: "A vertical asymptote is a line.",
    })).toEqual({
      chunkId: "33aee808f54ab566",
      book: "Calculus Volume 1",
      bookId: "openstax-calculus-volume-1",
      subject: "Engineering mathematics",
      chapter: "Limits",
      section: "2.2",
      page: null,
      text: "A vertical asymptote is a line.",
    });
  });

  it("keeps the interpreted request on a solver segment", () => {
    const event = adaptChatMessage(message("segment", {
      id: "seg-1",
      text: "19",
      source_type: "solver",
      citations: [],
      interpretation: "derivative of 5*t**2 - t at t = 2",
      request_source: "model",
    }));
    expect(event).toEqual({
      event: "segment",
      data: {
        id: "seg-1",
        text: "19",
        sourceType: "solver",
        citations: [],
        interpretation: "derivative of 5*t**2 - t at t = 2",
        requestSource: "model",
      },
    });
  });

  it("keeps the unverified flag on an estimate segment", () => {
    const event = adaptChatMessage(message("segment", {
      id: "seg-1",
      text: "Unverified estimate. The language model worked this out and no solver checked it. Treat the number as a guess.\n\nAnswer: 12",
      source_type: "model",
      citations: [],
      unverified: true,
    }));
    expect(event).toEqual({
      event: "segment",
      data: {
        id: "seg-1",
        text: "Unverified estimate. The language model worked this out and no solver checked it. Treat the number as a guess.\n\nAnswer: 12",
        sourceType: "model",
        citations: [],
        unverified: true,
      },
    });
  });
});

describe("indexed book menu", () => {
  it("uses the indexed book id in the menu", () => {
    expect(adaptBooks({
      books: [
        {
          book_id: "openstax-calculus-volume-1",
          title: "Calculus Volume 1",
          short_title: "Calculus Vol 1",
          subject: "mathematics",
          indexed_chunks: 54,
          chapters: [{ id: "2", title: "Limits" }],
        },
        {
          book_id: "openstax-university-physics-volume-2",
          title: "University Physics Volume 2",
          subject: "physics",
          indexed_chunks: 80,
        },
      ],
    })).toEqual([
      {
        id: "openstax-calculus-volume-1",
        title: "Calculus Volume 1",
        shortTitle: "Calculus Vol 1",
        subject: "Engineering mathematics",
        chapters: [{ id: "2", title: "Limits" }],
      },
      {
        id: "openstax-university-physics-volume-2",
        title: "University Physics Volume 2",
        shortTitle: "University Physics Volume 2",
        subject: "Physics",
        chapters: [],
      },
    ]);
  });
});

describe("BACKEND_LIVE_ROUTES", () => {
  it("keeps chat on the mock path until the route is listed", () => {
    process.env.BACKEND_LIVE_ROUTES = "";
    expect(isLive("chat")).toBe(false);
    expect(isLive("sources")).toBe(false);
    expect(isLive("books")).toBe(false);
    process.env.BACKEND_LIVE_ROUTES = "health,chat,books,sources,practice,grade";
    expect(isLive("chat")).toBe(true);
    expect(isLive("sources")).toBe(true);
    expect(isLive("books")).toBe(true);
  });
});

function message(event: string, data: unknown): SseMessage {
  return { event, data };
}
