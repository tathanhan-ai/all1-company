import { SpatialWorkspaceHost } from '@v2/components/spatial/SpatialWorkspaceHost.js';
import { readThemePref,resolveInitialSection } from '@v2/lib/portalNav.js';
import { PortalV2App, resolvePortalVersion } from '@v2/PortalV2App.js';
import { useCallback, useEffect, useMemo, useRef, useState, useSyncExternalStore } from 'react';

import { toMajorMinor } from './changelogData.js';
import { CharactersView } from './characters/ui/CharactersView.js';
import { AgentCardBar } from './components/AgentCardBar.js';
import { BottomToolbar } from './components/BottomToolbar.js';
import { ChangelogModal } from './components/ChangelogModal.js';
import { ConnectionIndicator } from './components/ConnectionIndicator.js';
import { DebugView } from './components/DebugView.js';
import { DirectoryModal } from './components/DirectoryModal.js';
import { EditActionBar } from './components/EditActionBar.js';
import { IntroBubble } from './components/IntroBubble.js';
import { LoadingScene } from './components/LoadingScene.js';
import { MigrationNotice } from './components/MigrationNotice.js';
import { SettingsModal } from './components/SettingsModal.js';
import { TerminalDrawer } from './components/TerminalDrawer.js';
import { TerminalHideRibbon } from './components/TerminalHideRibbon.js';
import { Tooltip } from './components/Tooltip.js';
import { Modal } from './components/ui/Modal.js';
import { VersionIndicator } from './components/VersionIndicator.js';
import { MobileZoomLevel, ZoomControls } from './components/ZoomControls.js';
import {
  CONVERSATION_SIDEBAR_WIDTH_PX,
  type DioramaCharacterStyle,
  type DioramaMoodId,
  OFFICE_CANVAS_TEST_ID,
} from './constants.js';
import type { ConversationSearchScope } from './conversations/ConversationList.js';
import { ConversationSearch } from './conversations/ConversationSearch.js';
import { ConversationSidebar } from './conversations/ConversationSidebar.js';
import { useConversationSidebar } from './conversations/useConversationSidebar.js';
import { answerPendingQuestionApi } from './crm/crmApi.js';
import { CrmAppShell } from './crm/CrmAppShell.js';
import type { CrmSectionId, CrmThemeMode, CrmViewLayout } from './crm/crmTypes.js';
import { QuestionPickerModal } from './crm/questions/QuestionPickerModal.js';
import {
  resolveDeskJumpViewMode,
  resolveInitialWorkspaceLayout,
  resolveStationToCrmSection,
  SpatialPipOverlay,
} from './crm/spatial/SpatialPipOverlay.js';
import { useDirectoryEditor } from './hooks/useDirectoryEditor.js';
import { useEditorActions } from './hooks/useEditorActions.js';
import { useEditorKeyboard } from './hooks/useEditorKeyboard.js';
import { useExtensionMessages } from './hooks/useExtensionMessages.js';
import { useIntroTour } from './hooks/useIntroTour.js';
import { useIsMobile } from './hooks/useIsMobile.js';
import { useKeyboardViewport } from './hooks/useKeyboardViewport.js';
import { useLaunchActions } from './hooks/useLaunchActions.js';
import { popClass, usePresence } from './hooks/usePresence.js';
import { useTerminalDrawer } from './hooks/useTerminalDrawer.js';
import { MobileMenu, MobileMenuButton } from './mobile/MobileMenu.js';
import { MobileShell } from './mobile/MobileShell.js';
import { useMobileMenu } from './mobile/useMobileMenu.js';
import { useMobileShell } from './mobile/useMobileShell.js';
import { MusicPlayer } from './music/MusicPlayer.js';
import { OfficeCanvas } from './office/components/OfficeCanvas.js';
import { ToolOverlay } from './office/components/ToolOverlay.js';
import { invalidate3DPortraits } from './office/diorama/characterPortraitBaker.js';
import {
  DioramaCanvas,
  type DioramaProjectFn,
  type StationDrawerTab,
} from './office/diorama/DioramaCanvas.js';
import { EditorState } from './office/editor/editorState.js';
import { EditorToolbar } from './office/editor/EditorToolbar.js';
import { OfficeState } from './office/engine/officeState.js';
import { exportLayoutToFile } from './office/layout/exportLayout.js';
import { isRotatable } from './office/layout/furnitureCatalog.js';
import { migrateLayoutColors } from './office/layout/layoutSerializer.js';
import { overlayProjection } from './office/projection.js';
import { getPetCount } from './office/sprites/petSpriteData.js';
import { EditTool, type OfficeLayout, TILE_SIZE } from './office/types.js';
import { isBrowserRuntime, isE2E } from './runtime.js';
import { installTestHooks } from './testHooks.js';
import { transport } from './transport/index.js';
import { serverToken } from './transport/serverToken.js';
import { UsageBars } from './usage/UsageBars.js';
import { useUsageBridge } from './usage/useUsageBridge.js';
import { type V4StateSnapshot, VnOfficeDrawer } from './vn/VnOfficeDrawer.js';
import { applyTrustRosterToCharacters } from './vn/vnOfficeDrawerHelpers.js';
import { type OfficeViewMode, VnTopControlBar } from './vn/VnTopControlBar.js';

// Game state lives outside React — updated imperatively by message handlers
const officeStateRef = { current: null as OfficeState | null };
const editorState = new EditorState();

// Test-only observability hooks (message/sound logs, addAgent wrapper, selectAgent).
// Installed only under the e2e harness so they never patch prototypes or grow
// unbounded logs in a real user's session.
if (isE2E) installTestHooks(officeStateRef);

function getOfficeState(): OfficeState {
  if (!officeStateRef.current) {
    officeStateRef.current = new OfficeState();
  }
  return officeStateRef.current;
}

function App() {
  // Browser runtime (dev or static dist): dispatch mock messages after the
  // useExtensionMessages listener has been registered.
  useEffect(() => {
    // browserMock is for Vite dev mode only (UI prototyping without a server).
    // In standalone server mode, the server sends all state over WebSocket.
    // In VS Code mode, the extension sends all state via postMessage.
    if (isBrowserRuntime && import.meta.env.DEV) {
      void import('./browserMock.js').then(({ dispatchMockMessages }) => dispatchMockMessages());
    }
  }, []);

  const editor = useEditorActions(getOfficeState, editorState);

  const isEditDirty = useCallback(
    () => editor.isEditMode && editor.isDirty,
    [editor.isEditMode, editor.isDirty],
  );

  const {
    agents,
    selectedAgent,
    agentTools,
    agentStatuses,
    agentSeenActivity,
    agentRoleMeta,
    rosterSyncSeq,
    pendingQuestions,
    setPendingQuestions,
    resolvedQuestionIds,
    choreographyPulse,
    subagentTools,
    subagentCharacters,
    layoutReady,
    layoutWasReset,
    loadedAssets,
    directories,
    directoryRejection,
    directorySaved,
    directorySuggestions,
    agentDirectoryNames,
    externalAssetDirectories,
    lastSeenVersion,
    extensionVersion,
    watchAllSessions,
    setWatchAllSessions,
    alwaysShowLabels,
    ghostHeadlessAgents,
    setGhostHeadlessAgents,
    hooksEnabled,
    hooksInstalled,
    hooksStatusSeq,
    hooksInfoShown,
    consentRequest,
    dismissConsentRequest,
    areaMappings,
    setAreaMappings,
    showAreas,
    setShowAreas,
    bypassPermissions,
    setBypassPermissions,
    showHostDirectories,
    setShowHostDirectories,
    officeReadOnly,
    terminalAvailable,
    terminalUnavailableReason,
    terminalAgentIds,
    cardAgents,
    saveCardOrder,
  } = useExtensionMessages(getOfficeState, editor.setLastSavedLayout, isEditDirty);
  const usage = useUsageBridge();

  // Show migration notice once layout reset is detected
  const [migrationNoticeDismissed, setMigrationNoticeDismissed] = useState(false);
  const showMigrationNotice = layoutWasReset && !migrationNoticeDismissed;

  const [isChangelogOpen, setIsChangelogOpen] = useState(false);
  const [isSettingsOpen, setIsSettingsOpen] = useState(false);
  // The Layout editor's panel, kept on screen while it rolls shut.
  const editorPanel = usePresence(editor.isEditMode);
  const sidebar = useConversationSidebar(terminalAvailable, officeReadOnly);
  const { hasSidebar } = sidebar;
  // The phone menu (recent conversations + Settings).
  const menu = useMobileMenu();
  const [isCharactersOpen, setIsCharactersOpen] = useState(false);
  const openCharacters = useCallback(() => {
    setIsSettingsOpen(false);
    setIsCharactersOpen(true);
  }, []);
  const closeCharacters = useCallback(() => setIsCharactersOpen(false), []);
  const [isHooksInfoOpen, setIsHooksInfoOpen] = useState(false);
  const [hooksTooltipDismissed, setHooksTooltipDismissed] = useState(false);
  const [isDebugMode, setIsDebugMode] = useState(false);
  const [alwaysShowOverlay, setAlwaysShowOverlay] = useState(false);

  // ── VN AI Office v4.1: 2D/3D Cozy Diorama, Stations & Trust Sync ──
  const [workspaceLayout, setWorkspaceLayout] = useState<CrmViewLayout>(() =>
    resolveInitialWorkspaceLayout({
      isBrowserRuntime,
      isE2E,
      search: typeof window !== 'undefined' ? window.location.search : '',
    }),
  );
  // Màn rộng mở thẳng Tổng quan; màn hẹp hoặc link ?the= mở trang chủ `chu`.
  const [crmSection, setCrmSection] = useState<CrmSectionId>(() =>
    typeof window === 'undefined'
      ? 'chu'
      : resolveInitialSection(window.location.search, window.innerWidth),
  );
  // Mặc định tối; trang `chu` vẫn sáng cho tới khi chủ tự chọn (xem useDarkFor).
  const [crmTheme, setCrmTheme] = useState<CrmThemeMode>(() => {
    try {
      const storage =
        typeof window !== 'undefined' && typeof window.localStorage?.getItem === 'function'
          ? window.localStorage
          : null;
      return readThemePref(storage).theme;
    } catch {
      return 'dark';
    }
  });
  const [viewMode, setViewMode] = useState<OfficeViewMode>('flat');
  const [pipZoom, setPipZoom] = useState<number>(1);
  const pipPanRef = useRef({ x: 0, y: 0 });
  const [pipDragMode3D, setPipDragMode3D] = useState<'pan' | 'orbit'>('pan');
  const [dioramaMood, setDioramaMood] = useState<DioramaMoodId>('sunny_afternoon');
  const [dioramaCharStyle, setDioramaCharStyle] = useState<DioramaCharacterStyle>('chibi');
  const [resetCameraSeq, setResetCameraSeq] = useState(0);
  const [activeDrawerTab, setActiveDrawerTab] = useState<StationDrawerTab | null>(null);
  const [v4State, setV4State] = useState<V4StateSnapshot | null>(null);
  const dioramaProjectionRef = useRef<DioramaProjectFn | null>(null);
  const seenChoreoIdsRef = useRef<Set<string | number>>(new Set());

  const handleSwitchViewMode = useCallback(
    (next: OfficeViewMode) => {
      if (next === 'diorama' && editor.isEditMode) {
        editor.handleToggleEditMode();
      }
      setViewMode(next);
    },
    [editor],
  );

  useEffect(() => {
    if (editor.isEditMode && viewMode === 'diorama') {
      setViewMode('flat');
    }
  }, [editor.isEditMode, viewMode]);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.metaKey || e.ctrlKey || e.altKey) return;
      const target = e.target as HTMLElement | null;
      if (
        target &&
        (target.tagName === 'INPUT' ||
          target.tagName === 'TEXTAREA' ||
          target.tagName === 'SELECT' ||
          target.isContentEditable ||
          target.closest('.xterm'))
      ) {
        return;
      }
      if ((e.key === 'v' || e.key === 'V') && !editor.isEditMode && !isCharactersOpen) {
        e.preventDefault();
        setViewMode((prev) => (prev === 'flat' ? 'diorama' : 'flat'));
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [editor.isEditMode, isCharactersOpen]);

  useEffect(() => {
    if (!isBrowserRuntime || import.meta.env.DEV || isE2E || !serverToken) return;
    void fetch('/api/auth/session-cookie', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ token: serverToken }),
    }).catch(() => {});
  }, []);

  const refreshV4State = useCallback(async () => {
    if (!isBrowserRuntime || import.meta.env.DEV || isE2E) return;
    try {
      const resp = await fetch(
        '/api/v4/state',
        serverToken ? { headers: { Authorization: `Bearer ${serverToken}` } } : undefined,
      );
      if (!resp.ok) return;
      const data = (await resp.json()) as V4StateSnapshot & {
        choreography?: Array<{
          id?: number | string;
          from_slug?: string | null;
          to_slug?: string | null;
          from_agent_id?: number;
          to_agent_id?: number | null;
          target_station?: string | null;
          bubble_text: string;
          badge_tone?: 'info' | 'success' | 'warning' | 'danger';
        }>;
      };
      setV4State(data);
      const os = getOfficeState();
      if (Array.isArray(data.trust_roster)) {
        applyTrustRosterToCharacters(data.trust_roster, os.characters, data.roster);
      }
      if (Array.isArray(data.choreography)) {
        const isFirstSync = seenChoreoIdsRef.current.size === 0;
        for (const ev of data.choreography) {
          const key = ev.id ?? `${ev.from_slug ?? ev.from_agent_id ?? ''}:${ev.bubble_text}`;
          if (!seenChoreoIdsRef.current.has(key)) {
            seenChoreoIdsRef.current.add(key);
            if (!isFirstSync) {
              const fromId =
                os.findAgentIdBySlug(ev.from_slug) ??
                (typeof ev.from_agent_id === 'number' ? ev.from_agent_id : null);
              const toId =
                os.findAgentIdBySlug(ev.to_slug) ??
                (typeof ev.to_agent_id === 'number' ? ev.to_agent_id : null);
              if (fromId !== null) {
                os.enqueueChoreography({
                  fromAgentId: fromId,
                  toAgentId: toId,
                  targetStation: ev.target_station ?? null,
                  bubbleText: ev.bubble_text,
                  badgeTone: ev.badge_tone ?? 'info',
                });
              }
            }
          }
        }
      }
    } catch {
      // Python Core (:8080) optional when running standalone UI only
    }
  }, []);

  useEffect(() => {
    if (!isBrowserRuntime || import.meta.env.DEV || isE2E) return;
    void refreshV4State();
    const timer = window.setInterval(() => {
      if (!document.hidden) void refreshV4State();
    }, 8000);
    return () => window.clearInterval(timer);
  }, [refreshV4State]);

  useEffect(() => {
    if (rosterSyncSeq === 0) return;
    invalidate3DPortraits();
    void refreshV4State();
  }, [rosterSyncSeq, refreshV4State]);

  const handleTriggerDemoChoreo = useCallback(async () => {
    const os = getOfficeState();
    const demoFromId = os.findAgentIdBySlug('content') ?? 3;
    const demoToId =
      os.findAgentIdBySlug('leader') ?? os.findAgentIdBySlug('san-pham-dao-tao') ?? 6;
    os.enqueueChoreography({
      fromAgentId: demoFromId,
      toAgentId: demoToId,
      bubbleText: 'Nộp nháp Content cho Trưởng phòng chấm chéo (>=8/10)!',
      badgeTone: 'info',
    });
    try {
      const resp = await fetch('/api/v4/choreography/emit', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...(serverToken ? { Authorization: `Bearer ${serverToken}` } : {}),
        },
        body: JSON.stringify({
          event_type: 'memory_cabinet_walk',
          from_slug: 'nghien-cuu',
          to_slug: null,
          target_station: 'memory-cabinet',
          bubble_text: 'Tra cứu Tủ Hồ Sơ VN-FTS5 (chỉ lấy VERIFIED)...',
          badge_tone: 'success',
        }),
      });
      if (!resp.ok) {
        throw new Error(`HTTP ${resp.status}`);
      }
    } catch {
      const fallbackResearcherId = os.findAgentIdBySlug('nghien-cuu') ?? 2;
      os.enqueueChoreography({
        fromAgentId: fallbackResearcherId,
        targetStation: 'memory-cabinet',
        bubbleText: 'Tra cứu Tủ Hồ Sơ VN-FTS5...',
        badgeTone: 'success',
      });
    }
  }, []);

  // Mobile shell (phones, touch tablets): office and terminal as sliding
  // full-screen pages with the cards in a bottom bar. Desktop keeps the
  // right-docked drawer.
  const isMobile = useIsMobile();
  // Software keyboard: whether it is up (the key bar shows), and the height
  // to clamp the shell to so the terminal shrinks (and the PTY resizes)
  // instead of hiding its input line under the keys (iOS only — Android
  // resizes the layout viewport itself).
  const keyboard = useKeyboardViewport(isMobile);
  // The office's imperative character selection, mirrored into React so the
  // card bars can restyle the focused agent's card on canvas taps.
  const focusedAgentId = useSyncExternalStore(
    useCallback((onChange: () => void) => getOfficeState().subscribeSelection(onChange), []),
    () => getOfficeState().selectedAgentId,
  );

  // Standalone only: every input here stays false/empty under VS Code. Owns the
  // active tab on both shells; the desktop-only bits (isOpen, width, resize)
  // are simply unread on mobile, where the sliding track plays the drawer.
  const terminalDrawer = useTerminalDrawer({
    terminalAgentIds,
    getOfficeState,
    agentTools,
    agentStatuses,
    agentSeenActivity,
    agentRoleMeta,
    besidePx: hasSidebar && sidebar.open ? CONVERSATION_SIDEBAR_WIDTH_PX : 0,
  });

  const { launch: launchIntoDirectory, resume: resumeAndFocus } = useLaunchActions(
    terminalDrawer.expectLaunch,
  );
  const mobileShell = useMobileShell({
    getOfficeState,
    terminalAgentIds,
    drawer: terminalDrawer,
    focusedAgentId,
    launchAgent: launchIntoDirectory,
  });

  // A launched or resumed agent comes in focused: once its terminal opens (the
  // pane and the active card already switch to it), select its character so
  // the office follows it and its card is tinted, and on the phone slide over
  // to it. Both are async — the server announces agentCreated, then
  // terminalSessionOpened — so the character exists by the time the drawer
  // reports the new pane. Only our own launches and resumes: the office is the
  // app's main screen, so a reload that re-announces live sessions must land
  // on the office.
  const { lastLaunched } = terminalDrawer;
  const { showTerminal: showMobileTerminal } = mobileShell;
  useEffect(() => {
    if (!lastLaunched) return;
    getOfficeState().selectAndFollow(lastLaunched.agentId);
    if (isMobile) showMobileTerminal();
    // Keyed on the launch alone: a later breakpoint change must not slide.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [lastLaunched]);

  const currentMajorMinor = toMajorMinor(extensionVersion);

  const handleWhatsNewDismiss = useCallback(() => {
    transport.send({ type: 'setLastSeenVersion', version: currentMajorMinor });
  }, [currentMajorMinor]);

  const handleOpenChangelog = useCallback(() => {
    setIsChangelogOpen(true);
    transport.send({ type: 'setLastSeenVersion', version: currentMajorMinor });
  }, [currentMajorMinor]);

  // Sync alwaysShowOverlay from persisted settings
  useEffect(() => {
    setAlwaysShowOverlay(alwaysShowLabels);
  }, [alwaysShowLabels]);

  const directoryEditor = useDirectoryEditor({
    directories,
    directoryRejection,
    directorySaved,
    areaMappings,
    setAreaMappings,
    getOfficeState,
  });

  const handleToggleDebugMode = useCallback(() => setIsDebugMode((prev) => !prev), []);
  const handleToggleAlwaysShowOverlay = useCallback(() => {
    setAlwaysShowOverlay((prev) => {
      const newVal = !prev;
      transport.send({ type: 'setAlwaysShowLabels', enabled: newVal });
      return newVal;
    });
  }, []);

  // Toggle "Display headless as ghosts". setGhostHeadlessAgents also updates the
  // renderer's module copy, so the office redraws on the next frame.
  const handleToggleGhostHeadlessAgents = useCallback(() => {
    const next = !ghostHeadlessAgents;
    setGhostHeadlessAgents(next);
    transport.send({ type: 'setGhostHeadlessAgents', enabled: next });
  }, [ghostHeadlessAgents, setGhostHeadlessAgents]);

  const handleSelectAgent = useCallback((id: number) => {
    transport.send({ type: 'focusAgent', id });
  }, []);

  // The Intro's wire-facing state machine — which asks survive being mooted,
  // when a hooksStatus is this tour's install verdict — lives in useIntroTour
  // (pure reducer in introTourState.ts); the App only wires it to the bubble.
  const {
    intro,
    installFailed,
    installPending,
    onChoice: handleConsentChoice,
    onClose: handleIntroClose,
  } = useIntroTour({ consentRequest, hooksInstalled, hooksStatusSeq, dismissConsentRequest });

  // The Settings surface renders one provider today; its checkbox binds to
  // the Claude row of the per-provider install-state map.
  const claudeHooksInstalled = hooksInstalled['claude'] === true;

  // Mutate Directory→Area mappings locally + send to server. Updates OfficeState in
  // the same tick so a follow-up agentCreated picks up the new mapping.
  const handleAreaMappingChange = useCallback(
    (directoryName: string, areaLabel: string, action: 'add' | 'remove') => {
      const current = areaMappings[directoryName] ?? [];
      let nextLabels: string[];
      if (action === 'add') {
        if (current.includes(areaLabel)) return;
        nextLabels = [...current, areaLabel];
      } else {
        nextLabels = current.filter((l) => l !== areaLabel);
      }
      const next = { ...areaMappings };
      if (nextLabels.length === 0) {
        delete next[directoryName];
      } else {
        next[directoryName] = nextLabels;
      }
      setAreaMappings(next);
      getOfficeState().setAreaMappings(next);
      transport.send({ type: 'saveAreaMappings', mappings: next });
    },
    [areaMappings, setAreaMappings],
  );

  // Toggle global Show Areas — persisted via setShowAreas message; runs server-
  // side through configPersistence.
  const onToggleShowAreas = useCallback(() => {
    const next = !showAreas;
    setShowAreas(next);
    transport.send({ type: 'setShowAreas', enabled: next });
  }, [showAreas, setShowAreas]);

  // When AREA_PAINT is active in the editor, force the overlay on even if the
  // user has toggled Show Areas off globally — they need to see what they're
  // editing. The selected area's overlay is alpha-bumped via activeAreaLabel.
  const isEditingAreas = editor.isEditMode && editorState.activeTool === EditTool.AREA_PAINT;
  const effectiveShowAreas = isEditingAreas || showAreas;
  const activeAreaLabel = isEditingAreas ? editor.selectedAreaLabel : null;

  // e2e: register the component-scoped editor-action drivers + the effective
  // show-areas gate on the test-hooks namespace (module-load installTestHooks
  // can't reach these React callbacks). The action drivers bypass canvas
  // pixel→tile geometry — the handlers still own undo/dirty/rebuild; for specs
  // that drive the real canvas gesture instead, getTileCenter projects a tile
  // to canvas CSS pixels with the renderer's own zoom + pan. Guarded on isE2E.
  useEffect(() => {
    if (!isE2E || typeof window === 'undefined') return;
    const hooks = (window.__pixelAgentsTestHooks ??= {});
    hooks.editorTileAction = (col, row) => editor.handleEditorTileAction(col, row);
    hooks.editorEraseAction = (col, row) => editor.handleEditorEraseAction(col, row);
    hooks.editorDrop = (uid, col, row, duplicate = false) =>
      editor.handleDrop(uid, col, row, { duplicate });
    hooks.getTileCenter = (col, row) => {
      const canvas = document.querySelector(`[data-testid="${OFFICE_CANVAS_TEST_ID}"]`);
      if (!canvas) return null;
      const projection = overlayProjection(
        getOfficeState().getLayout(),
        canvas.getBoundingClientRect(),
        editor.zoom,
        editor.panRef.current,
        window.devicePixelRatio || 1,
      );
      return {
        x: projection.toScreenX((col + 0.5) * TILE_SIZE),
        y: projection.toScreenY((row + 0.5) * TILE_SIZE),
      };
    };
    hooks.getShowAreas = () => effectiveShowAreas;
  }, [
    editor.handleEditorTileAction,
    editor.handleEditorEraseAction,
    editor.handleDrop,
    editor.zoom,
    editor.panRef,
    effectiveShowAreas,
  ]);

  const containerRef = useRef<HTMLDivElement>(null);

  const [editorTickForKeyboard, setEditorTickForKeyboard] = useState(0);
  useEditorKeyboard(
    // the Characters view has its own undo and shortcuts
    editor.isEditMode && !isCharactersOpen,
    editorState,
    editor.handleDeleteSelected,
    editor.handleRotateSelected,
    editor.handleToggleState,
    editor.handleUndo,
    editor.handleRedo,
    useCallback(() => setEditorTickForKeyboard((n) => n + 1), []),
    editor.handleToggleEditMode,
  );

  const handleCloseAgent = useCallback((id: number) => {
    transport.send({ type: 'closeAgent', id });
  }, []);

  const { reveal: revealTerminal } = terminalDrawer;
  const handleClick = useCallback(
    (agentId: number) => {
      // If clicked agent is a sub-agent, focus the parent's terminal instead
      const os = getOfficeState();
      const clickedChar = os.characters.get(agentId);
      const clickedSlug = clickedChar?.roleSlug?.trim().toLowerCase();
      if (
        clickedSlug &&
        pendingQuestions.some((q) => q.role_slug.trim().toLowerCase() === clickedSlug)
      ) {
        if (isBrowserRuntime && !isE2E) {
          setWorkspaceLayout((prev) => (prev === 'spatial' ? 'crm_pip' : prev));
        }
      }
      const focusId = os.terminalOwnerOf(agentId);
      transport.send({ type: 'focusAgent', id: focusId });
      const leadId = os.characters.get(focusId)?.leadAgentId;
      const terminalId =
        leadId !== undefined && !terminalAgentIds.includes(focusId) ? leadId : focusId;
      if (terminalAgentIds.includes(terminalId)) {
        revealTerminal(terminalId);
        if (isMobile) showMobileTerminal();
      }
    },
    [terminalAgentIds, isMobile, pendingQuestions, revealTerminal, showMobileTerminal],
  );

  const handleChangeWorkspaceLayout = useCallback(
    (next: CrmViewLayout) => {
      if (workspaceLayout === 'crm' && next !== 'crm') {
        setViewMode('flat');
        if (next === 'crm_pip') {
          // Opening Mini PiP directly starts in whole-office overview (1x centered)
          const os = getOfficeState();
          os.breakCameraFollow();
          setPipZoom(1);
          pipPanRef.current = { x: 0, y: 0 };
        }
      }
      if (next === 'spatial' && isMobile) {
        const os = getOfficeState();
        os.breakCameraFollow();
        editor.panRef.current = { x: 0, y: 0 };
        editor.handleZoomChange(2);
      }
      setWorkspaceLayout(next);
    },
    [workspaceLayout, isMobile, editor],
  );

  const handleResetPipOverview = useCallback(() => {
    const os = getOfficeState();
    os.breakCameraFollow();
    os.selectedAgentId = null;
    setPipZoom(1);
    pipPanRef.current = { x: 0, y: 0 };
    setResetCameraSeq((s) => s + 1);
  }, []);

  const handleJumpToAgentDesk = useCallback(
    (roleSlug: string, seatUid?: string) => {
      const os = getOfficeState();
      let targetId = os.findAgentIdBySlug(roleSlug);
      if (targetId === null && seatUid) {
        for (const [id, ch] of os.characters.entries()) {
          if (ch.seatId === seatUid) {
            targetId = id;
            break;
          }
        }
      }
      setViewMode((prevMode) => resolveDeskJumpViewMode(workspaceLayout, prevMode));
      setWorkspaceLayout((prev) => (prev === 'crm' ? 'crm_pip' : prev));
      if (targetId !== null) {
        os.selectAndFollow(targetId);
      }
    },
    [workspaceLayout],
  );

  const handleSpatialStationClick = useCallback(
    (tab: StationDrawerTab) => {
      if (workspaceLayout === 'crm_pip') {
        setCrmSection(resolveStationToCrmSection(tab));
        return;
      }
      if (isBrowserRuntime && !isE2E && tab === 'ceo') {
        setCrmSection('approvals');
        setWorkspaceLayout('crm');
        return;
      }
      setActiveDrawerTab(tab);
    },
    [workspaceLayout],
  );

  // Desktop card click. A card with a terminal pane is its tab: show that
  // pane and select + follow the character. Without one (VS Code, or a
  // watch-only standalone session) ask the host to raise the agent's own
  // terminal — VS Code shows the editor terminal, standalone has nothing to
  // show — and select its character so the office follows the click.
  const { select: selectTerminal } = terminalDrawer;
  const handleCardSelect = useCallback(
    (agentId: number) => {
      if (terminalAgentIds.includes(agentId)) {
        selectTerminal(agentId);
        return;
      }
      transport.send({ type: 'focusAgent', id: agentId });
      getOfficeState().selectAndFollow(agentId);
    },
    [terminalAgentIds, selectTerminal],
  );

  // A running conversation pressed in the desktop sidebar: its agent, as its
  // card would show it (its terminal pane, or focus without one). The phone's
  // menu takes mobileShell.openAgent.
  // The conversation search: open (and where it looks) or null.
  const [conversationSearch, setConversationSearch] = useState<ConversationSearchScope | null>(
    null,
  );

  const openAgentFromSidebar = useCallback(
    (agentId: number) => {
      getOfficeState().selectAndFollow(agentId);
      handleCardSelect(agentId);
    },
    [handleCardSelect],
  );

  const officeState = getOfficeState();

  // Merged set of Directories the Areas dropdown can map: host-contributed ones plus
  // every distinct Directory an agent has run in this session (deduped by name; name
  // is the areaMappings key / seat-bias identity, path is only the React list key).
  const areaDirectories = useMemo(() => {
    const byName = new Map<string, { name: string; path: string }>();
    for (const f of directories) byName.set(f.name, f);
    for (const name of agentDirectoryNames) {
      if (!byName.has(name)) byName.set(name, { name, path: name });
    }
    return [...byName.values()];
  }, [directories, agentDirectoryNames]);

  // The Areas the office defines, offered as a multi-select in the Directory
  // modal. Read straight off the layout (imperative state) on each render, so a
  // layout that loaded — or an Area just added in the editor — is in the list
  // the next time the modal opens.
  const areaLabels = (officeState.getLayout().areas ?? []).map((area) => area.label);

  // Areas authoring is available when the layout already defines areas, or when
  // there is at least one mappable Directory. Decouples the Areas UI from VS Code
  // multi-root workspaces (fixes single-root VS Code AND standalone, where
  // directories is always empty).
  const areasAvailable =
    (officeState.getLayout().areas?.length ?? 0) > 0 || areaDirectories.length > 0;

  const handleExportLayout = useCallback(() => {
    exportLayoutToFile(getOfficeState().getLayout());
  }, []);

  const handleImportLayout = useCallback(
    (file: File) => {
      // Browser-native import (standalone): read + validate + apply directly,
      // bypassing the layoutLoaded message whose dirty guard would skip it.
      if (
        isEditDirty() &&
        !window.confirm('Replace the current layout? Unsaved edits will be lost.')
      ) {
        return;
      }
      const reader = new FileReader();
      reader.onload = () => {
        try {
          const imported = JSON.parse(String(reader.result)) as Record<string, unknown>;
          // Match the VS Code guard, plus the furniture-array check VS Code omits
          // (migrate + rebuild iterate furniture and would throw on a non-array).
          if (
            imported.version !== 1 ||
            !Array.isArray(imported.tiles) ||
            !Array.isArray(imported.furniture)
          ) {
            window.alert('Invalid layout file.');
            return;
          }
          const migrated = migrateLayoutColors(imported as unknown as OfficeLayout);
          getOfficeState().rebuildFromLayout(migrated);
          editor.setLastSavedLayout(migrated);
          transport.send({
            type: 'saveLayout',
            layout: migrated as unknown as Record<string, unknown>,
          });
          editor.markClean();
        } catch {
          window.alert('Failed to read or parse layout file.');
        }
      };
      reader.readAsText(file);
    },
    [isEditDirty, editor],
  );

  // Force dependency on editorTickForKeyboard to propagate keyboard-triggered re-renders
  void editorTickForKeyboard;

  // Show "Press R to rotate" hint when a rotatable item is selected or being placed
  const showRotateHint =
    editor.isEditMode &&
    (() => {
      if (editorState.selectedFurnitureUid) {
        const item = officeState
          .getLayout()
          .furniture.find((f) => f.uid === editorState.selectedFurnitureUid);
        if (item && isRotatable(item.type)) return true;
      }
      if (
        editorState.activeTool === EditTool.FURNITURE_PLACE &&
        isRotatable(editorState.placingType)
      ) {
        return true;
      }
      return false;
    })();

  if (workspaceLayout === 'crm' || workspaceLayout === 'crm_pip') {
    const pipPendingCount = v4State?.pending_decisions_count ?? 0;
    const portalVersion = resolvePortalVersion(
      typeof window !== 'undefined' ? window.location.search : '',
    );

    const sharedSpatialStage = !layoutReady ? (
      <LoadingScene />
    ) : viewMode === 'diorama' ? (
      <DioramaCanvas
        officeState={officeState}
        mood={dioramaMood}
        characterStyle={dioramaCharStyle}
        showAreas={false}
        pendingRedLaneCount={pipPendingCount}
        resetCameraSeq={resetCameraSeq}
        projectionRef={dioramaProjectionRef}
        onCharacterClick={handleClick}
        onStationClick={handleSpatialStationClick}
        tapSelectsFirst={false}
        leftDragMode={pipDragMode3D}
        initialDistance={34.5}
      />
    ) : (
      <div className="pixel-2d-stage w-full h-full">
        <OfficeCanvas
          officeState={officeState}
          onClick={handleClick}
          onStationClick={handleSpatialStationClick}
          isEditMode={false}
          editorState={editorState}
          onEditorTileAction={editor.handleEditorTileAction}
          onEditorEraseAction={editor.handleEditorEraseAction}
          onEditorSelectionChange={editor.handleEditorSelectionChange}
          onDeleteSelected={editor.handleDeleteSelected}
          onRotateSelected={editor.handleRotateSelected}
          onDrop={editor.handleDrop}
          editorTick={editor.editorTick}
          zoom={pipZoom}
          onZoomChange={setPipZoom}
          panRef={pipPanRef}
          showAreas={pipZoom >= 2}
          activeAreaLabel={null}
          tapSelectsFirst={false}
          wheelZooms
        />
      </div>
    );

    if (portalVersion === 'v1') {
      return (
        <div className="w-full h-full relative overflow-hidden">
          <CrmAppShell
            activeSection={crmSection}
            onSectionChange={setCrmSection}
            viewLayout={workspaceLayout}
            onViewLayoutChange={handleChangeWorkspaceLayout}
            wsPendingQuestions={pendingQuestions}
            wsResolvedQuestionIds={resolvedQuestionIds}
            onJumpToAgentDesk={handleJumpToAgentDesk}
          />
          {workspaceLayout === 'crm_pip' ? (
            <SpatialPipOverlay
              visible
              viewMode={viewMode}
              onToggleViewMode={handleSwitchViewMode}
              onExpandFull={() => handleChangeWorkspaceLayout('spatial')}
              onClose={() => handleChangeWorkspaceLayout('crm')}
              pipZoom={pipZoom}
              onChangePipZoom={setPipZoom}
              dragMode3D={pipDragMode3D}
              onChangeDragMode3D={setPipDragMode3D}
              onResetOverview={handleResetPipOverview}
            >
              {sharedSpatialStage}
            </SpatialPipOverlay>
          ) : null}
        </div>
      );
    }

    return (
      <div className="w-full h-full relative overflow-hidden">
        <SpatialWorkspaceHost
          viewLayout={workspaceLayout}
          viewMode={viewMode}
          onToggleViewMode={handleSwitchViewMode}
          onExpandFull={() => handleChangeWorkspaceLayout('spatial')}
          onCloseSpatial={() => handleChangeWorkspaceLayout('crm')}
          pipZoom={pipZoom}
          onChangePipZoom={setPipZoom}
          dragMode3D={pipDragMode3D}
          onChangeDragMode3D={setPipDragMode3D}
          onResetOverview={handleResetPipOverview}
          activeAgentsCount={agents.length}
          crmContent={
            <PortalV2App
              activeSection={crmSection}
              onSectionChange={setCrmSection}
              theme={crmTheme}
              onThemeChange={setCrmTheme}
              viewLayout={workspaceLayout}
              onViewLayoutChange={handleChangeWorkspaceLayout}
              wsPendingQuestions={pendingQuestions}
              wsResolvedQuestionIds={resolvedQuestionIds}
              wsChoreographyPulse={choreographyPulse}
              onJumpToAgentDesk={handleJumpToAgentDesk}
            />
          }
          spatialStage={sharedSpatialStage}
        />
      </div>
    );
  }

  if (!layoutReady) {
    return <LoadingScene />;
  }

  // The office region is shared by both shells: desktop mounts it as the
  // flexing left half of the split view (the terminal panel docks beside it);
  // mobile mounts it as the first page of the sliding track. containerRef
  // (ToolOverlay geometry) rides along either way.
  const pendingRedLaneCount = v4State?.pending_decisions_count ?? 0;
  const vnLiveAreas = effectiveShowAreas || (v4State !== null && !isE2E);
  const vnLiveOverlay = alwaysShowOverlay || (v4State !== null && !isE2E);

  const officeRegion = (
    <div
      ref={containerRef}
      className={`relative h-full overflow-hidden ${isMobile ? 'w-full' : 'flex-1 min-w-0'}`}
    >
      {viewMode === 'diorama' ? (
        <DioramaCanvas
          officeState={officeState}
          mood={dioramaMood}
          characterStyle={dioramaCharStyle}
          showAreas={vnLiveAreas}
          pendingRedLaneCount={pendingRedLaneCount}
          resetCameraSeq={resetCameraSeq}
          projectionRef={dioramaProjectionRef}
          onCharacterClick={handleClick}
          onStationClick={handleSpatialStationClick}
          tapSelectsFirst={isMobile}
        />
      ) : (
        <OfficeCanvas
          officeState={officeState}
          onClick={handleClick}
          onStationClick={handleSpatialStationClick}
          isEditMode={editor.isEditMode}
          editorState={editorState}
          onEditorTileAction={editor.handleEditorTileAction}
          onEditorEraseAction={editor.handleEditorEraseAction}
          onEditorSelectionChange={editor.handleEditorSelectionChange}
          onDeleteSelected={editor.handleDeleteSelected}
          onRotateSelected={editor.handleRotateSelected}
          onDrop={editor.handleDrop}
          editorTick={editor.editorTick}
          zoom={editor.zoom}
          onZoomChange={editor.handleZoomChange}
          panRef={editor.panRef}
          showAreas={vnLiveAreas}
          activeAreaLabel={activeAreaLabel}
          tapSelectsFirst={isMobile}
        />
      )}

      {!isDebugMode && !isE2E && (
        <VnTopControlBar
          viewMode={viewMode}
          onToggleViewMode={handleSwitchViewMode}
          mood={dioramaMood}
          onMoodChange={setDioramaMood}
          characterStyle={dioramaCharStyle}
          onToggleCharacterStyle={() =>
            setDioramaCharStyle((prev) => (prev === 'chibi' ? 'voxel' : 'chibi'))
          }
          onResetCamera={() => {
            const os = getOfficeState();
            os.breakCameraFollow();
            os.selectedAgentId = null;
            editor.panRef.current = { x: 0, y: 0 };
            if (isMobile) {
              editor.handleZoomChange(2);
            }
            setResetCameraSeq((s) => s + 1);
          }}
          activeDrawerTab={activeDrawerTab}
          onOpenStation={(tab) => setActiveDrawerTab((prev) => (prev === tab ? null : tab))}
          pendingRedLaneCount={pendingRedLaneCount}
          onTriggerDemoChoreo={() => {
            void handleTriggerDemoChoreo();
          }}
          onBackToCrm={isBrowserRuntime && !isE2E ? () => setWorkspaceLayout('crm') : undefined}
          isMobile={isMobile}
        />
      )}

      {!isDebugMode ? (
        <>
          {/* Mobile: pinch replaces the zoom buttons, and the toolbar's
                jobs move to the card bar (+) and the floating Settings button. */}
          {isMobile ? (
            <MobileZoomLevel zoom={editor.zoom} />
          ) : (
            <ZoomControls
              zoom={editor.zoom}
              onZoomChange={editor.handleZoomChange}
              sidebar={hasSidebar ? { open: sidebar.open, onToggle: sidebar.toggle } : undefined}
            />
          )}

          {/* The provider's plan usage, top-left (Settings → Usage Bars). */}
          {usage.status?.installed && (
            <UsageBars
              limits={usage.limits}
              providerName={usage.status.providerName}
              mobile={isMobile}
            />
          )}

          {/* Vignette overlay (2D dark pixel canvas only — keeps 3D Cozy Diorama sunlit edge-to-edge) */}
          {viewMode === 'flat' && (
            <div
              className="absolute inset-0 pointer-events-none"
              style={{ background: 'var(--vignette)' }}
            />
          )}

          {editor.isEditMode && editor.isDirty && (
            <EditActionBar editor={editor} editorState={editorState} />
          )}

          {showRotateHint && (
            <div
              className="absolute left-1/2 -translate-x-1/2 z-11 bg-accent-bright text-white text-sm py-3 px-8 rounded-none border-2 border-accent shadow-pixel pointer-events-none whitespace-nowrap"
              style={{ top: editor.isDirty ? 64 : 8 }}
            >
              Rotate (R)
            </div>
          )}

          {editorPanel.mounted &&
            (() => {
              const selUid = editorState.selectedFurnitureUid;
              const selColor = selUid
                ? (officeState.getLayout().furniture.find((f) => f.uid === selUid)?.color ?? null)
                : null;
              return (
                <EditorToolbar
                  className={popClass(editorPanel.closing)}
                  activeTool={editorState.activeTool}
                  selectedTileType={editorState.selectedTileType}
                  selectedFurnitureType={editorState.placingType}
                  selectedFurnitureUid={selUid}
                  selectedFurnitureColor={selColor}
                  floorColor={editorState.floorColor}
                  wallColor={editorState.wallColor}
                  selectedWallSet={editorState.selectedWallSet}
                  onToolChange={editor.handleToolChange}
                  onTileTypeChange={editor.handleTileTypeChange}
                  onFloorColorChange={editor.handleFloorColorChange}
                  onWallColorChange={editor.handleWallColorChange}
                  onWallSetChange={editor.handleWallSetChange}
                  onSelectedFurnitureColorChange={editor.handleSelectedFurnitureColorChange}
                  pickedFurnitureColor={editorState.pickedFurnitureColor}
                  onPickedFurnitureColorChange={editor.handlePickedFurnitureColorChange}
                  onColorPickToggle={editor.handleColorPickToggle}
                  onFurnitureTypeChange={editor.handleFurnitureTypeChange}
                  loadedAssets={loadedAssets}
                  activePetTypes={officeState.getActivePetTypes()}
                  petCount={getPetCount()}
                  onPetToggle={editor.handlePetToggle}
                  carpetVariant={editor.carpetVariant}
                  carpetColor={editor.carpetColor}
                  carpetAccentColor={editor.carpetAccentColor}
                  onCarpetVariantChange={editor.handleCarpetVariantChange}
                  onCarpetColorChange={editor.handleCarpetColorChange}
                  onCarpetAccentColorChange={editor.handleCarpetAccentColorChange}
                  areas={officeState.getLayout().areas ?? []}
                  selectedAreaLabel={editor.selectedAreaLabel}
                  directories={areaDirectories}
                  areasAvailable={areasAvailable}
                  areaMappings={areaMappings}
                  onSelectArea={editor.handleSelectArea}
                  onAddArea={editor.handleAddArea}
                  onRemoveArea={editor.handleRemoveArea}
                  onRenameArea={editor.handleRenameArea}
                  onAreaColorChange={editor.handleAreaColorChange}
                  onAreaMappingChange={handleAreaMappingChange}
                />
              );
            })()}

          {/* The office's own layer: the characters' labels and bubbles stack
              among themselves (OVERLAY_*_Z_INDEX) inside this box, which sits
              at z 0 — so every piece of UI over the office (zoom buttons,
              toolbar, cards, editor panels) always draws above them. */}
          <div className="absolute inset-0 z-0 pointer-events-none">
            <ToolOverlay
              officeState={officeState}
              agents={agents}
              agentTools={agentTools}
              subagentTools={subagentTools}
              subagentCharacters={subagentCharacters}
              containerRef={containerRef}
              zoom={editor.zoom}
              panRef={editor.panRef}
              onCloseAgent={handleCloseAgent}
              alwaysShowOverlay={vnLiveOverlay}
              viewMode={viewMode}
              dioramaMood={dioramaMood}
              dioramaProjectionRef={dioramaProjectionRef}
            />
          </div>
        </>
      ) : (
        <DebugView
          agents={agents}
          selectedAgent={selectedAgent}
          agentTools={agentTools}
          agentStatuses={agentStatuses}
          subagentTools={subagentTools}
          officeState={officeState}
          onSelectAgent={handleSelectAgent}
        />
      )}

      {/* Hooks first-run tooltip. Gated on hooksInstalled (the hooksStatus
          message), NOT the hooksEnabled preference: hooksEnabled defaults true
          while first-run consent is still pending, and announcing "Instant
          Detection Active" before anything is installed would be a lie. */}
      {hooksEnabled && claudeHooksInstalled && !hooksInfoShown && !hooksTooltipDismissed && (
        <Tooltip
          title="Instant Detection Active"
          position="top-right"
          onDismiss={() => {
            setHooksTooltipDismissed(true);
            transport.send({ type: 'setHooksInfoShown' });
          }}
        >
          <span className="text-sm text-text leading-none">
            Your agents now respond in real-time.{' '}
            <span
              className="text-accent cursor-pointer underline"
              onClick={() => {
                setIsHooksInfoOpen(true);
                setHooksTooltipDismissed(true);
                transport.send({ type: 'setHooksInfoShown' });
              }}
            >
              View more
            </span>
          </span>
        </Tooltip>
      )}

      {officeReadOnly && (
        <div className="absolute mobile-safe-top left-1/2 -translate-x-1/2 z-10 text-sm text-text-muted pointer-events-none select-none whitespace-nowrap">
          View only
        </div>
      )}

      {/* A read-only office gets no toolbar: launching, layout editing and every
          setting would be refused by the server anyway. */}
      {!isMobile && !officeReadOnly && (
        <BottomToolbar
          isEditMode={editor.isEditMode}
          onToggleEditMode={editor.handleToggleEditMode}
          isSettingsOpen={isSettingsOpen}
          onToggleSettings={() => setIsSettingsOpen((v) => !v)}
          // Where there is a conversation sidebar, Settings lives only at its
          // foot (shut, it is one click away), never also in the toolbar.
          showSettings={!hasSidebar}
          isCharactersOpen={isCharactersOpen}
          onOpenCharacters={openCharacters}
          directories={directories}
          onAddDirectory={directoryEditor.add}
          onEditDirectory={directoryEditor.edit}
          terminalAvailable={terminalAvailable}
          terminalUnavailableReason={terminalUnavailableReason}
          onLaunch={launchIntoDirectory}
        />
      )}

      {/* Mobile: the menu button floats top-left; the menu holds the recent
            conversations and Settings (the layout editor stays desktop-only —
            its tools are drag/hover-driven). The roster opens from the arrow
            on the + card (MobileAgentBar). */}
      {isMobile && !isDebugMode && !officeReadOnly && (isE2E || terminalAvailable) && (
        <MobileMenuButton active={menu.open} onClick={menu.show} />
      )}

      {/* The office radio: bottom-right, centred on a phone (the version label sits above it). */}
      {!isDebugMode && <MusicPlayer mobile={isMobile} />}

      <VersionIndicator
        currentVersion={extensionVersion}
        lastSeenVersion={lastSeenVersion}
        hideUpdateNotice={officeReadOnly}
        onDismiss={handleWhatsNewDismiss}
        onOpenChangelog={handleOpenChangelog}
      />

      {intro && (
        <IntroBubble
          officeState={officeState}
          headline={intro.headline}
          disclosure={intro.disclosure}
          containerRef={containerRef}
          zoom={editor.zoom}
          panRef={editor.panRef}
          installFailed={installFailed}
          installPending={installPending}
          onChoice={handleConsentChoice}
          onClose={handleIntroClose}
          escapeSuppressed={
            isSettingsOpen ||
            isCharactersOpen ||
            isChangelogOpen ||
            isHooksInfoOpen ||
            showMigrationNotice ||
            editor.isEditMode
          }
        />
      )}

      <ConnectionIndicator />
    </div>
  );

  return (
    // Desktop: split view — the office region flexes to fill the space left of
    // the terminal panel. Mobile: a column — the sliding office/terminal track
    // on top, the agent-card bar pinned along the bottom.
    <div
      className={`w-full h-full relative overflow-hidden flex ${isMobile ? 'flex-col' : ''}`}
      style={
        isMobile && keyboard.clampHeight !== null ? { height: keyboard.clampHeight } : undefined
      }
    >
      {isMobile ? (
        <MobileShell
          office={officeRegion}
          shell={mobileShell}
          drawer={terminalDrawer}
          agentIds={cardAgents}
          terminalAgentIds={terminalAgentIds}
          focusedAgentId={focusedAgentId}
          terminalAvailable={terminalAvailable}
          terminalUnavailableReason={terminalUnavailableReason}
          directories={directories}
          onAddDirectory={directoryEditor.add}
          onEditDirectory={directoryEditor.edit}
          onCloseAgent={handleCloseAgent}
          onReorder={officeReadOnly ? undefined : saveCardOrder}
          onOpenCharacters={officeReadOnly ? undefined : openCharacters}
          keyboardOpen={keyboard.keyboardOpen}
          menuSwipe={officeReadOnly ? undefined : menu.swipe}
          viewMode={viewMode}
          characterStyle={dioramaCharStyle}
          agentRoleMeta={agentRoleMeta}
        />
      ) : (
        <>
          {hasSidebar && (
            <ConversationSidebar
              open={sidebar.open}
              onResume={resumeAndFocus}
              onOpenAgent={openAgentFromSidebar}
              statusFor={terminalDrawer.statusFor}
              isSettingsOpen={isSettingsOpen}
              onToggleSettings={() => setIsSettingsOpen((v) => !v)}
              onSearch={setConversationSearch}
            />
          )}

          {officeRegion}

          {/* The same cards, in the same order, as the phone's bar: every
              main agent, external sessions included. A card with a terminal
              pane is its tab (standalone); any other raises the agent's
              editor terminal where there is one (VS Code) and selects its
              character. */}
          {!(isDebugMode && !terminalAvailable) && (
            <AgentCardBar
              agentIds={cardAgents}
              activeAgentId={terminalAvailable ? terminalDrawer.shownAgentId : null}
              focusedAgentId={focusedAgentId}
              getAppearance={terminalDrawer.getAppearance}
              statusFor={terminalDrawer.statusFor}
              onSelect={handleCardSelect}
              onClose={handleCloseAgent}
              onReorder={officeReadOnly ? undefined : saveCardOrder}
              viewMode={viewMode}
              characterStyle={dioramaCharStyle}
              agentRoleMeta={agentRoleMeta}
              trailing={
                terminalAvailable && terminalAgentIds.length > 0 ? (
                  <TerminalHideRibbon shown={terminalDrawer.isOpen} onHide={terminalDrawer.close} />
                ) : undefined
              }
            />
          )}

          {/* Standalone with a terminal: terminalAvailable is only ever true when
              the server reports a working PTY to a tokened session, which VS
              Code's surface never does. In flow as a flex sibling so the office
              region reflows beside it instead of being overlaid. */}
          {terminalAvailable && (
            <TerminalDrawer
              agentIds={terminalAgentIds}
              shownAgentId={terminalDrawer.shownAgentId}
              isOpen={terminalDrawer.isOpen}
              widthPx={terminalDrawer.widthPx}
              onResizeStart={terminalDrawer.onResizeStart}
              onStatusChange={terminalDrawer.onStatusChange}
            />
          )}
        </>
      )}

      {/* Hooks info modal. Top level, beside the other modals: inside the
          office region it would sit in the mobile shell's transformed track,
          and a transformed ancestor is the containing block of position:
          fixed — the modal would size to the 200%-wide track. */}
      <Modal
        isOpen={isHooksInfoOpen}
        onClose={() => setIsHooksInfoOpen(false)}
        title="Instant Detection is ON"
        zIndex={52}
      >
        <div className="text-base text-text px-10" style={{ lineHeight: 1.4 }}>
          <p className="mb-8">Your Pixel Agents office now reacts in real-time:</p>
          <ul className="mb-8 pl-18 list-disc m-0">
            <li className="text-sm mb-2">Permission prompts appear instantly</li>
            <li className="text-sm mb-2">Turn completions detected the moment they happen</li>
            <li className="text-sm mb-2">Sound notifications play immediately</li>
          </ul>
          <p className="mb-12 text-text-muted">
            This works through Claude Code Hooks, small event listeners that notify Pixel Agents
            whenever something happens in your Claude sessions.
          </p>
          <div className="text-center">
            <button
              onClick={() => setIsHooksInfoOpen(false)}
              className="py-4 px-20 text-lg bg-accent text-white border-2 border-accent rounded-none cursor-pointer shadow-pixel"
            >
              Got it
            </button>
          </div>
          <p className="mt-8 text-xs text-text-muted text-center">
            To disable, go to Settings {'>'} Instant Detection
          </p>
        </div>
      </Modal>
      {/* Rendered at the composition root, not inside a launch surface: the
          drawer that opens it lives in BottomToolbar on desktop and
          MobileAgentBar on mobile, and both close as soon as it appears. */}
      <DirectoryModal
        isOpen={directoryEditor.modal.open}
        editing={directoryEditor.modal.editing}
        error={directoryEditor.error}
        suggestions={directorySuggestions}
        areas={areaLabels}
        assignedAreas={directoryEditor.assignedAreas}
        onSubmit={directoryEditor.submit}
        onDelete={directoryEditor.remove}
        onClose={directoryEditor.close}
      />

      <ChangelogModal
        isOpen={isChangelogOpen}
        onClose={() => setIsChangelogOpen(false)}
        currentVersion={extensionVersion}
      />

      {isMobile && !officeReadOnly && (
        <MobileMenu
          open={menu.open}
          onOpen={menu.show}
          onClose={menu.close}
          swipeRef={menu.swipe}
          onOpenSettings={() => setIsSettingsOpen(true)}
          showConversations={terminalAvailable}
          onResume={resumeAndFocus}
          onOpenAgent={mobileShell.openAgent}
          statusFor={terminalDrawer.statusFor}
          onSearch={setConversationSearch}
        />
      )}

      {/* Every conversation, searched (the sidebar's search field, "See all"). */}
      <ConversationSearch
        scope={conversationSearch}
        onClose={() => setConversationSearch(null)}
        onResume={(sessionId, directoryPath) => {
          resumeAndFocus(sessionId, directoryPath);
          if (isMobile) menu.close();
        }}
        onOpenAgent={(agentId) => {
          if (isMobile) {
            mobileShell.openAgent(agentId);
            menu.close();
          } else {
            openAgentFromSidebar(agentId);
          }
        }}
        statusFor={terminalDrawer.statusFor}
        roomy={isMobile}
      />

      {isCharactersOpen && !officeReadOnly && (
        <CharactersView phone={isMobile} onClose={closeCharacters} />
      )}

      <SettingsModal
        isOpen={isSettingsOpen}
        onClose={() => setIsSettingsOpen(false)}
        isDebugMode={isDebugMode}
        onToggleDebugMode={handleToggleDebugMode}
        alwaysShowOverlay={alwaysShowOverlay}
        onToggleAlwaysShowOverlay={handleToggleAlwaysShowOverlay}
        ghostHeadlessAgents={ghostHeadlessAgents}
        onToggleGhostHeadlessAgents={handleToggleGhostHeadlessAgents}
        externalAssetDirectories={externalAssetDirectories}
        watchAllSessions={watchAllSessions}
        onToggleWatchAllSessions={() => {
          const newVal = !watchAllSessions;
          setWatchAllSessions(newVal);
          transport.send({ type: 'setWatchAllSessions', enabled: newVal });
        }}
        hooksInstalled={claudeHooksInstalled}
        onToggleHooksEnabled={() => {
          // Toggle the DISPLAYED state (actual install), not the preference: when the two disagree — preference on,
          // nothing installed while consent is pending — toggling the preference would turn hooks OFF for a user
          // asking for ON. No optimistic local update either; both backends answer with the truthful hooksStatus this
          // checkbox renders, so it lands correct instead of flickering when an install fails. The providerId is
          // ECHOED from that row (never originated here), so nothing sends until the row has arrived.
          const [rowProviderId] =
            Object.entries(hooksInstalled).find(([id]) => id === 'claude') ?? [];
          if (rowProviderId !== undefined) {
            transport.send({
              type: 'setHooksEnabled',
              providerId: rowProviderId,
              enabled: !claudeHooksInstalled,
            });
          }
        }}
        showAreas={showAreas}
        onToggleShowAreas={onToggleShowAreas}
        showAreasAvailable={areasAvailable}
        bypassPermissions={bypassPermissions}
        onToggleBypassPermissions={() => {
          const newVal = !bypassPermissions;
          setBypassPermissions(newVal);
          transport.send({ type: 'setBypassPermissions', enabled: newVal });
        }}
        showHostDirectories={showHostDirectories}
        onToggleShowHostDirectories={() => {
          const newVal = !showHostDirectories;
          setShowHostDirectories(newVal);
          transport.send({ type: 'setShowHostDirectories', enabled: newVal });
        }}
        onExportLayout={handleExportLayout}
        onImportLayout={handleImportLayout}
      />

      {showMigrationNotice && (
        <MigrationNotice onDismiss={() => setMigrationNoticeDismissed(true)} />
      )}

      {activeDrawerTab && (
        <VnOfficeDrawer
          tab={activeDrawerTab}
          onTabChange={setActiveDrawerTab}
          onClose={() => setActiveDrawerTab(null)}
          v4State={v4State}
          onRefreshState={refreshV4State}
          rosterSyncSeq={rosterSyncSeq}
        />
      )}

      {isBrowserRuntime && !isE2E && pendingQuestions.length > 0 && (
        <div className="vn-crm-root" style={{ position: 'static', width: 0, height: 0 }}>
          <QuestionPickerModal
            questionBatch={pendingQuestions[0]}
            onSubmitAnswer={(qid, act, ans) => {
              void answerPendingQuestionApi(qid, act, ans).then(() => {
                setPendingQuestions((prev) => prev.filter((item) => item.question_id !== qid));
              });
            }}
            onDelegateToClaude={(qid) => {
              void answerPendingQuestionApi(qid, 'delegate_to_claude', {}).then(() => {
                setPendingQuestions((prev) => prev.filter((item) => item.question_id !== qid));
              });
            }}
          />
        </div>
      )}
    </div>
  );
}

export default App;
