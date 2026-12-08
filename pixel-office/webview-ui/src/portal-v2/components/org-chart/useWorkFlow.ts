// Polls the team's live work flow while the org chart is on screen and turns new steps into packets.
import { useCallback, useEffect, useRef, useState } from 'react';

import {
  applyFlowFeed,
  EMPTY_FLOW_POLL,
  fetchFlowFeed,
  FLOW_POLL_MS,
  FLOW_REPLAY_COUNT,
  type FlowEvent,
  type FlowLaunch,
  type FlowPollState,
  launchesFor,
  launchLifetimeMs,
  type LiveRoleState,
} from './workFlowApi.js';

export interface WorkFlowState {
  events: FlowEvent[];
  states: Record<string, LiveRoleState>;
  launches: FlowLaunch[];
  /** Animate these steps again (default: the newest few). */
  replay: (events?: readonly FlowEvent[]) => void;
}

export function useWorkFlow(enabled = true, fetchImpl: typeof fetch = fetch): WorkFlowState {
  const [events, setEvents] = useState<FlowEvent[]>([]);
  const [states, setStates] = useState<Record<string, LiveRoleState>>({});
  const [launches, setLaunches] = useState<FlowLaunch[]>([]);
  const pollRef = useRef<FlowPollState>(EMPTY_FLOW_POLL);
  const seqRef = useRef(0);
  const timersRef = useRef(new Set<ReturnType<typeof setTimeout>>());

  const launch = useCallback((batch: readonly FlowEvent[]) => {
    if (batch.length === 0) return;
    seqRef.current += 1;
    const now = Date.now();
    const next = launchesFor(batch, seqRef.current, now);
    const keys = new Set(next.map((l) => l.key));
    setLaunches((prev) => [...prev, ...next]);
    const timer = setTimeout(() => {
      timersRef.current.delete(timer);
      setLaunches((prev) => prev.filter((l) => !keys.has(l.key)));
    }, launchLifetimeMs(next, now));
    timersRef.current.add(timer);
  }, []);

  useEffect(() => {
    if (!enabled) return;
    let cancelled = false;
    let inFlight = false;
    const poll = async () => {
      if (inFlight) return;
      if (typeof document !== 'undefined' && document.visibilityState === 'hidden') return;
      inFlight = true;
      try {
        const feed = await fetchFlowFeed(pollRef.current.cursor, fetchImpl);
        if (cancelled || !feed) return;
        const { next, fresh, reset } = applyFlowFeed(pollRef.current, feed);
        const changed = next.events !== pollRef.current.events;
        pollRef.current = next;
        if (changed || reset) setEvents(next.events);
        if (!reset) setStates(feed.trang_thai);
        launch(fresh);
      } finally {
        inFlight = false;
      }
    };
    void poll();
    const id = setInterval(() => void poll(), FLOW_POLL_MS);
    return () => {
      cancelled = true;
      clearInterval(id);
    };
  }, [enabled, fetchImpl, launch]);

  useEffect(() => {
    const timers = timersRef.current;
    return () => {
      for (const t of timers) clearTimeout(t);
      timers.clear();
    };
  }, []);

  const replay = useCallback(
    (batch?: readonly FlowEvent[]) => {
      launch(
        batch && batch.length > 0 ? batch : pollRef.current.events.slice(-FLOW_REPLAY_COUNT),
      );
    },
    [launch],
  );

  return { events, states, launches, replay };
}
