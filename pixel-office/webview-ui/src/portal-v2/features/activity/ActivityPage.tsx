// Nhật ký: dòng chảy công việc của đội, mở sẵn trong cột giữa.
import { useWorkFlow } from '@v2/components/org-chart/useWorkFlow.js';
import type { FlowChartIndex } from '@v2/components/org-chart/workFlowApi.js';
import { WorkFlowFeed } from '@v2/components/org-chart/WorkFlowFeed.js';
import type { PortalV2Context } from '@v2/PortalV2App.js';

const EMPTY_INDEX: FlowChartIndex = {
  idBySlug: new Map(),
  parentOf: new Map(),
  knownIds: new Set(),
  boxes: new Map(),
  edgePathByChildId: {},
};

// eslint-disable-next-line @typescript-eslint/no-unused-vars
export function ActivityPage(_props: { ctx: PortalV2Context }) {
  const flow = useWorkFlow();
  return (
    <div data-testid="activity-page" className="flex flex-col gap-3">
      <h1 className="text-lg font-semibold">Nhật ký</h1>
      <div className="relative min-h-96">
        <WorkFlowFeed
          events={flow.events}
          states={flow.states}
          index={EMPTY_INDEX}
          open
          onToggle={() => undefined}
          onReplay={() => undefined}
        />
      </div>
    </div>
  );
}
