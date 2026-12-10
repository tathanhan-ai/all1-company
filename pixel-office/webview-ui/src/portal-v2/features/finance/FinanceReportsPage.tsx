// typescript ~5.9 / src/portal-v2/features/finance/FinanceReportsPage.tsx / Two-Way Statement, CSV Import/Export & Conversational Accountant
import {
  type AccountantChatMessageItem,
  type BankStatementLineItem,
  fetchFinanceLedgerApi,
  fetchSafetyAuditApi,
  type FinanceCostItem,
  type FinanceLedgerSnapshot,
  type FinanceOrderItem,
  formatRoiPct,
  formatVnd,
  normalizeNfc,
  postJson,
  type SafetyAuditPayload,
} from '@v2/api/portalApi.js';
import { Badge } from '@v2/components/ui/badge.js';
import { Button } from '@v2/components/ui/button.js';
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@v2/components/ui/card.js';
import {
  Credenza,
  CredenzaBody,
  CredenzaContent,
  CredenzaDescription,
  CredenzaFooter,
  CredenzaHeader,
  CredenzaTitle,
} from '@v2/components/ui/credenza.js';
import { Input } from '@v2/components/ui/input.js';
import { Label } from '@v2/components/ui/label.js';
import {
  PaginationBar,
  useClientPagination,
} from '@v2/components/ui/pagination-bar.js';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@v2/components/ui/tabs.js';
import { Textarea } from '@v2/components/ui/textarea.js';
import { formatRoleDisplayName } from '@v2/lib/humanizeBusinessText.js';
import { cn } from '@v2/lib/utils.js';
import type { PortalV2Context } from '@v2/PortalV2App.js';
import {
  AlertCircle,
  ArrowDownLeft,
  ArrowRight,
  ArrowUpRight,
  Bot,
  CheckCircle2,
  Cpu,
  Download,
  FileSpreadsheet,
  History,
  Link2,
  MessageSquareText,
  PencilLine,
  QrCode,
  Receipt,
  Search,
  Send,
  ShieldCheck,
  Upload,
  UserCheck,
  Wallet,
  X,
} from 'lucide-react';
import { type ChangeEvent, useCallback, useEffect, useMemo, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';

const ORDER_AMOUNT_CHIPS = [
  { label: '490k', value: '490000' },
  { label: '1,99 triệu', value: '1990000' },
  { label: '4,9 triệu', value: '4900000' },
  { label: '9,9 triệu', value: '9900000' },
] as const;

const COST_AMOUNT_CHIPS = [
  { label: '200k', value: '200000' },
  { label: '500k', value: '500000' },
  { label: '2 triệu', value: '2000000' },
  { label: '5 triệu', value: '5000000' },
] as const;

const COST_GROUP_OPTIONS = [
  'Quảng cáo',
  'Bộ não AI',
  'Sản xuất Media',
  'Vận hành',
] as const;

const SAMPLE_BANK_CSV = [
  'Ngày GD,Mã GD,Tiền vào,Tiền ra,Nội dung',
  '2026-12-03,MB-88201,2000000,0,Anh Minh chuyen khoan dat coc goi khoi dong',
  '2026-12-03,MB-88202,0,350000,Thanh toan phi ten mien va hosting thang 12',
].join('\n');

function formatCompactVndAxis(val: number): string {
  const n = Number(val) || 0;
  if (n === 0) return '0đ';
  const abs = Math.abs(n);
  if (abs >= 1_000_000_000) {
    return `${(n / 1_000_000_000).toLocaleString('vi-VN', { maximumFractionDigits: 1 })} tỷ`;
  }
  if (abs >= 1_000_000) {
    return `${(n / 1_000_000).toLocaleString('vi-VN', { maximumFractionDigits: 1 })}tr`;
  }
  if (abs >= 1_000) {
    return `${Math.round(n / 1_000)}k`;
  }
  return `${n}đ`;
}

interface FinanceTooltipPayloadItem {
  value?: number | string;
  payload?: { label?: string; fill?: string };
}

function FinanceChartTooltip({
  active,
  payload,
  label,
}: {
  active?: boolean;
  payload?: FinanceTooltipPayloadItem[];
  label?: string;
}) {
  if (!active || !payload || payload.length === 0) return null;
  const rawVal = Number(payload[0]?.value ?? 0) || 0;
  return (
    <div
      data-testid="finance-chart-tooltip"
      className="rounded-lg border border-border bg-popover px-3 py-2 text-xs text-popover-foreground shadow-md"
    >
      <div className="font-medium text-muted-foreground">{label}</div>
      <div className="mt-0.5 text-sm font-bold tabular-nums text-popover-foreground">
        {formatVnd(rawVal)}
      </div>
    </div>
  );
}

interface SelectedLedgerTarget {
  kind: 'cost' | 'order' | 'statement';
  ref: string;
  label: string;
  amountVnd: number;
}

export function FinanceReportsPage({ ctx }: { ctx: PortalV2Context }) {
  const [busy, setBusy] = useState(false);
  const [safetyAudit, setSafetyAudit] = useState<SafetyAuditPayload | null>(null);
  const [ledger, setLedger] = useState<FinanceLedgerSnapshot | null>(null);

  // VietQR / SePay Order Form
  const [customerName, setCustomerName] = useState('');
  const [productName, setProductName] = useState('Gói Khởi Động');
  const [orderAmount, setOrderAmount] = useState('4900000');
  const [createdOrderQr, setCreatedOrderQr] = useState<{
    orderCode: string;
    transferMemo: string;
    qrImageUrl?: string;
  } | null>(null);

  // AI / Ads Cost Form
  const [costTitle, setCostTitle] = useState('');
  const [costAmount, setCostAmount] = useState('500000');
  const [costGroup, setCostGroup] = useState<string>('Quảng cáo');
  const [costSavedInfo, setCostSavedInfo] = useState<string | null>(null);

  // CSV Import Modal State
  const [csvModalOpen, setCsvModalOpen] = useState(false);
  const [csvBankCode, setCsvBankCode] = useState('MB');
  const [csvText, setCsvText] = useState('');
  const [csvImportBanner, setCsvImportBanner] = useState<string | null>(null);

  // Quick Direct Adjustment / Match Modal State
  const [quickAdjustTarget, setQuickAdjustTarget] = useState<SelectedLedgerTarget | null>(null);
  const [quickNewAmount, setQuickNewAmount] = useState('');
  const [quickMatchOrder, setQuickMatchOrder] = useState('');
  const [quickReason, setQuickReason] = useState('');

  // Conversational Accountant State & Ledger Search Filter
  const [senderRole, setSenderRole] = useState<'owner' | 'accountant_human'>('owner');
  const [accountantName, setAccountantName] = useState('Kế toán nội bộ');
  const [linkedTarget, setLinkedTarget] = useState<SelectedLedgerTarget | null>(null);
  const [chatInput, setChatInput] = useState('');
  const [ledgerSearch, setLedgerSearch] = useState('');

  const reloadLedger = useCallback(async () => {
    const snap = await fetchFinanceLedgerApi();
    if (snap) setLedger(snap);
  }, []);

  useEffect(() => {
    void reloadLedger();
    void fetchSafetyAuditApi().then((res) => {
      if (res) setSafetyAudit(res);
    });
  }, [reloadLedger]);

  const roi = ctx.v4State?.finance_roi;
  const revenue = ledger?.summary.net_revenue_vnd ?? roi?.net_revenue_vnd ?? 0;
  const depositReceived = ledger?.summary.deposit_received_vnd ?? 0;
  const cost = ledger?.summary.total_cost_vnd ?? roi?.total_cost_vnd ?? 0;
  const profit = ledger?.summary.net_profit_vnd ?? roi?.net_profit_vnd ?? revenue - cost;
  const roiPct = roi?.monthly_roi_pct ?? 0;
  const unmatchedCount = ledger?.summary.unmatched_count ?? 0;
  const unmatchedInflow = ledger?.summary.unmatched_inflow_vnd ?? 0;
  const pendingOrdersCount = ledger?.summary.pending_orders_count ?? 0;

  const financeBars = [
    { label: 'Thực thu SePay', soTien: revenue + depositReceived, fill: 'var(--chart-2)' },
    { label: 'Chi phí hiệu lực', soTien: cost, fill: 'var(--chart-4)' },
    { label: 'Lãi ròng', soTien: Math.max(0, profit), fill: 'var(--chart-1)' },
  ];

  const modelRecs = ctx.v4State?.model_eval_recommendations ?? [];
  const statementLines = useMemo(() => ledger?.statement_lines ?? [], [ledger]);
  const orders = useMemo(() => ledger?.orders ?? [], [ledger]);
  const costs = useMemo(() => ledger?.costs ?? [], [ledger]);
  const adjustments = useMemo(() => ledger?.adjustments ?? [], [ledger]);
  const messages = useMemo(() => ledger?.messages ?? [], [ledger]);
  const unmatchedLines = useMemo(
    () => statementLines.filter((s) => s.reconcile_status === 'unmatched'),
    [statementLines],
  );
  const openOrders = useMemo(
    () => orders.filter((o) => o.payment_status === 'pending' || o.payment_status === 'partial_deposit'),
    [orders],
  );

  const normLedgerQuery = ledgerSearch.trim().toLowerCase();

  const filteredUnmatched = useMemo(() => {
    if (!normLedgerQuery) return unmatchedLines;
    return unmatchedLines.filter((s) =>
      `${s.ref} ${s.tx_ref} ${s.description} ${s.bank_code} ${s.accountant_note}`
        .toLowerCase()
        .includes(normLedgerQuery),
    );
  }, [unmatchedLines, normLedgerQuery]);

  const filteredOtherStatements = useMemo(() => {
    const rest = statementLines.filter((s) => s.reconcile_status !== 'unmatched');
    if (!normLedgerQuery) return rest;
    return rest.filter((s) =>
      `${s.ref} ${s.tx_ref} ${s.description} ${s.bank_code} ${s.matched_order_code ?? ''} ${s.accountant_note}`
        .toLowerCase()
        .includes(normLedgerQuery),
    );
  }, [statementLines, normLedgerQuery]);

  const filteredOrders = useMemo(() => {
    if (!normLedgerQuery) return orders;
    return orders.filter((o) =>
      `${o.order_code} ${o.customer_name} ${o.product_name} ${o.accountant_note}`
        .toLowerCase()
        .includes(normLedgerQuery),
    );
  }, [orders, normLedgerQuery]);

  const filteredCosts = useMemo(() => {
    if (!normLedgerQuery) return costs;
    return costs.filter((c) =>
      `${c.ref} ${c.title} ${c.cost_group} ${c.cost_date} ${c.accountant_note}`
        .toLowerCase()
        .includes(normLedgerQuery),
    );
  }, [costs, normLedgerQuery]);

  const filteredAdjustments = useMemo(() => {
    if (!normLedgerQuery) return adjustments;
    return adjustments.filter((a) =>
      `${a.target_ref} ${a.actor_name} ${a.reason} ${a.action_type}`
        .toLowerCase()
        .includes(normLedgerQuery),
    );
  }, [adjustments, normLedgerQuery]);

  const allLedgerEntries = useMemo(() => {
    type UnifiedEntry =
      | { kind: 'statement'; stmt: BankStatementLineItem }
      | { kind: 'order'; ord: FinanceOrderItem }
      | { kind: 'cost'; cost: FinanceCostItem };
    const merged: UnifiedEntry[] = [];
    for (const stmt of filteredUnmatched) merged.push({ kind: 'statement', stmt });
    for (const ord of filteredOrders) merged.push({ kind: 'order', ord });
    for (const cost of filteredCosts) merged.push({ kind: 'cost', cost });
    for (const stmt of filteredOtherStatements) merged.push({ kind: 'statement', stmt });
    return merged;
  }, [filteredUnmatched, filteredOrders, filteredCosts, filteredOtherStatements]);

  const allLedgerPage = useClientPagination(allLedgerEntries, 8);
  const unmatchedPage = useClientPagination(filteredUnmatched, 8);
  const ordersPage = useClientPagination(filteredOrders, 8);
  const costsPage = useClientPagination(filteredCosts, 8);
  const auditPage = useClientPagination(filteredAdjustments, 8);

  const handleCreateVietQrOrder = async () => {
    if (!productName.trim()) return;
    setBusy(true);
    try {
      const res = await postJson<{
        order_code?: string;
        transfer_content?: string;
        transfer_memo?: string;
        qr_image_url?: string;
      }>('/api/v4/orders/create', {
        customer_name: normalizeNfc(customerName || 'Khách lẻ'),
        product_name: normalizeNfc(productName),
        amount_vnd: Number(orderAmount) || 0,
      });
      setCreatedOrderQr({
        orderCode: res.data.order_code ?? '',
        transferMemo: res.data.transfer_content ?? res.data.transfer_memo ?? '',
        qrImageUrl: res.data.qr_image_url,
      });
      setCustomerName('');
      await Promise.all([reloadLedger(), ctx.onRefresh()]);
    } finally {
      setBusy(false);
    }
  };

  const handleRecordCost = async () => {
    if (!costTitle.trim()) return;
    setBusy(true);
    setCostSavedInfo(null);
    try {
      await postJson('/api/v4/finance/cost', {
        title: normalizeNfc(costTitle),
        cost_group: normalizeNfc(costGroup),
        amount_vnd: Number(costAmount) || 0,
        agent_slug: 'so-lieu',
      });
      setCostSavedInfo(
        `Đã ghi nhận khoản chi ${formatVnd(Number(costAmount) || 0)} (${costGroup}).`,
      );
      setCostTitle('');
      await Promise.all([reloadLedger(), ctx.onRefresh()]);
    } finally {
      setBusy(false);
    }
  };

  const handleCsvFileUpload = async (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const text = await file.text();
    setCsvText(text);
  };

  const handleImportCsv = async () => {
    if (!csvText.trim()) return;
    setBusy(true);
    try {
      const res = await postJson<{ ok?: boolean; summary_message?: string; error?: string }>(
        '/api/v4/finance/statement/import-csv',
        {
          csv_text: csvText,
          bank_code: csvBankCode,
        },
      );
      if (res.data.summary_message) {
        setCsvImportBanner(res.data.summary_message);
      }
      setCsvModalOpen(false);
      setCsvText('');
      await Promise.all([reloadLedger(), ctx.onRefresh()]);
    } finally {
      setBusy(false);
    }
  };

  const handleSendAccountantMessage = async (overrideMessage?: string) => {
    const content = (overrideMessage ?? chatInput).trim();
    if (!content) return;
    setBusy(true);
    try {
      const res = await postJson<{
        ok?: boolean;
        ledger?: FinanceLedgerSnapshot;
      }>('/api/v4/finance/accountant/chat', {
        message_text: normalizeNfc(content),
        sender_role: senderRole,
        sender_name:
          senderRole === 'accountant_human'
            ? normalizeNfc(accountantName || 'Kế toán nội bộ')
            : 'Chủ doanh nghiệp',
        linked_ref: linkedTarget?.ref ?? null,
      });
      if (res.data.ledger) {
        setLedger(res.data.ledger);
      } else {
        await reloadLedger();
      }
      if (!overrideMessage) {
        setChatInput('');
      }
    } finally {
      setBusy(false);
    }
  };

  const handleResolveProposal = async (
    msg: AccountantChatMessageItem,
    decision: 'apply' | 'reject',
  ) => {
    setBusy(true);
    try {
      const res = await postJson<{ ok?: boolean; ledger?: FinanceLedgerSnapshot }>(
        '/api/v4/finance/adjustments/apply',
        {
          decision,
          proposal_message_id: msg.id,
          actor_name:
            senderRole === 'accountant_human'
              ? normalizeNfc(accountantName || 'Kế toán nội bộ')
              : 'Chủ doanh nghiệp',
        },
      );
      if (res.data.ledger) {
        setLedger(res.data.ledger);
      } else {
        await reloadLedger();
      }
      await ctx.onRefresh();
    } finally {
      setBusy(false);
    }
  };

  const openQuickAdjust = (target: SelectedLedgerTarget) => {
    setQuickAdjustTarget(target);
    setQuickNewAmount(String(target.amountVnd));
    setQuickMatchOrder(openOrders[0]?.order_code ?? '');
    setQuickReason('');
  };

  const handleSubmitQuickAdjust = async (actionOverride?: 'void_entry' | 'ignore_statement') => {
    if (!quickAdjustTarget) return;
    setBusy(true);
    try {
      const actionType =
        actionOverride ??
        (quickAdjustTarget.kind === 'statement' ? 'match_order' : 'update_amount');
      const res = await postJson<{ ok?: boolean; ledger?: FinanceLedgerSnapshot }>(
        '/api/v4/finance/adjustments/apply',
        {
          decision: 'apply',
          target_type: quickAdjustTarget.kind,
          target_ref: quickAdjustTarget.ref,
          action_type: actionType,
          new_amount_vnd:
            actionType === 'void_entry' ? 0 : Number(quickNewAmount) || quickAdjustTarget.amountVnd,
          matched_order_code:
            actionType === 'match_order' ? quickMatchOrder.trim().toUpperCase() : undefined,
          reason:
            normalizeNfc(quickReason) ||
            (actionType === 'void_entry'
              ? 'Hủy bút toán nhập nhầm'
              : actionType === 'match_order'
                ? `Khớp sao kê vào đơn ${quickMatchOrder}`
                : 'Điều chỉnh số liệu đối soát thực tế'),
          actor_name:
            senderRole === 'accountant_human'
              ? normalizeNfc(accountantName || 'Kế toán nội bộ')
              : 'Chủ doanh nghiệp',
        },
      );
      if (res.data.ledger) {
        setLedger(res.data.ledger);
      } else {
        await reloadLedger();
      }
      setQuickAdjustTarget(null);
      await ctx.onRefresh();
    } finally {
      setBusy(false);
    }
  };

  const pinTargetToChat = (target: SelectedLedgerTarget, draftPrompt?: string) => {
    setLinkedTarget(target);
    if (draftPrompt) {
      setChatInput(draftPrompt);
    }
  };

  const quickChatChips = useMemo(() => {
    if (linkedTarget?.kind === 'cost') {
      return [
        `Sửa ${linkedTarget.ref} xuống ${Math.round(linkedTarget.amountVnd / 10).toLocaleString('vi-VN')}đ do nhập dư số 0`,
        `Hủy khoản ${linkedTarget.ref} do nhập trùng`,
        `Ghi chú: Đã kiểm tra hóa đơn chứng từ hợp lệ cho ${linkedTarget.ref}`,
      ];
    }
    if (linkedTarget?.kind === 'statement') {
      const firstOrd = openOrders[0]?.order_code ?? 'DH...';
      return [
        `Khớp sao kê ${linkedTarget.ref} vào đơn ${firstOrd} (tiền cọc khách chuyển)`,
        `Ghi chú: Đang chờ khách xác nhận mã đơn cho ${linkedTarget.ref}`,
      ];
    }
    if (linkedTarget?.kind === 'order') {
      return [
        `Điều chỉnh giá trị đơn ${linkedTarget.ref} theo ưu đãi đã duyệt`,
        `Ghi chú: Khách hẹn thanh toán nốt phần còn lại trong tuần này`,
      ];
    }
    return [
      'Giải thích chi tiết vì sao dòng tiền đang âm?',
      'Kiểm tra các giao dịch sao kê chưa khớp lệnh',
      'Tóm tắt các khoản chi lớn nhất trong kỳ',
    ];
  }, [linkedTarget, openOrders]);

  return (
    <div className="space-y-3.5" data-testid="v2-finance-page">
      {csvImportBanner ? (
        <div className="flex items-center justify-between gap-2 rounded-xl border border-emerald-500/35 bg-emerald-500/10 px-4 py-2.5 text-xs text-emerald-800 dark:text-emerald-200">
          <div className="flex items-center gap-2">
            <CheckCircle2 className="size-4 shrink-0" aria-hidden="true" />
            <span>{csvImportBanner}</span>
          </div>
          <button
            type="button"
            onClick={() => setCsvImportBanner(null)}
            className="rounded p-1 hover:bg-emerald-500/15"
            aria-label="Đóng thông báo"
          >
            <X className="size-3.5" />
          </button>
        </div>
      ) : null}

      {/* 1. Summary KPI Row (@container/main responsive 2x2 -> 4-col) */}
      <div className="grid grid-cols-2 gap-3 @3xl/main:grid-cols-4 @3xl/main:gap-4">
        <Card className="py-3.5 @xl/main:py-4">
          <CardHeader className="flex flex-row items-center justify-between px-3.5 pb-1 @xl/main:px-6">
            <CardTitle className="text-xs font-medium text-muted-foreground">
              Tiền đã thu (SePay, sao kê)
            </CardTitle>
            <Wallet className="size-4 shrink-0 text-emerald-600" aria-hidden="true" />
          </CardHeader>
          <CardContent className="px-3.5 @xl/main:px-6">
            <div className="text-lg font-bold tabular-nums @xl/main:text-2xl">
              {formatVnd(revenue)}
            </div>
            {depositReceived > 0 ? (
              <p className="mt-0.5 text-[11px] text-emerald-600 dark:text-emerald-400">
                + {formatVnd(depositReceived)} tiền cọc đang chờ thu nốt
              </p>
            ) : null}
          </CardContent>
        </Card>

        <Card className="py-3.5 @xl/main:py-4">
          <CardHeader className="flex flex-row items-center justify-between px-3.5 pb-1 @xl/main:px-6">
            <CardTitle className="text-xs font-medium text-muted-foreground">
              Tổng chi (AI và quảng cáo)
            </CardTitle>
            <Receipt className="size-4 shrink-0 text-amber-500" aria-hidden="true" />
          </CardHeader>
          <CardContent className="px-3.5 @xl/main:px-6">
            <div className="text-lg font-bold tabular-nums @xl/main:text-2xl">
              {formatVnd(cost)}
            </div>
            {adjustments.length > 0 ? (
              <p className="mt-0.5 text-[11px] text-muted-foreground">
                Đã cập nhật {adjustments.length} bút toán điều chỉnh
              </p>
            ) : null}
          </CardContent>
        </Card>

        <Card
          className={cn(
            'py-3.5 @xl/main:py-4',
            unmatchedCount > 0 && 'border-amber-500/45 bg-amber-500/5',
          )}
        >
          <CardHeader className="flex flex-row items-center justify-between px-3.5 pb-1 @xl/main:px-6">
            <CardTitle className="text-xs font-medium text-muted-foreground">
              Sao kê chờ khớp và đơn chờ thu
            </CardTitle>
            <AlertCircle
              className={cn(
                'size-4 shrink-0',
                unmatchedCount > 0 ? 'text-amber-500' : 'text-muted-foreground',
              )}
              aria-hidden="true"
            />
          </CardHeader>
          <CardContent className="px-3.5 @xl/main:px-6">
            <div className="text-lg font-bold tabular-nums @xl/main:text-2xl">
              {unmatchedCount > 0 ? `${unmatchedCount} khoản treo` : `${pendingOrdersCount} đơn chờ`}
            </div>
            <p className="mt-0.5 text-[11px] text-muted-foreground">
              {unmatchedCount > 0
                ? `${formatVnd(unmatchedInflow)} chưa rõ mã đơn · Cần đối soát`
                : `${pendingOrdersCount} mã VietQR đang chờ khách chuyển khoản`}
            </p>
          </CardContent>
        </Card>

        <Card className="py-3.5 @xl/main:py-4">
          <CardHeader className="flex flex-row items-center justify-between px-3.5 pb-1 @xl/main:px-6">
            <CardTitle className="text-xs font-medium text-muted-foreground">
              Lợi nhuận ròng và tỉ suất sinh lời
            </CardTitle>
            <Cpu className="size-4 shrink-0 text-primary" aria-hidden="true" />
          </CardHeader>
          <CardContent className="px-3.5 @xl/main:px-6">
            <div
              className={cn(
                'text-lg font-bold tabular-nums @xl/main:text-2xl',
                profit < 0 && 'text-rose-600 dark:text-rose-400',
                profit > 0 && 'text-emerald-600 dark:text-emerald-400',
              )}
            >
              {formatVnd(profit)}
            </div>
            <p className="mt-0.5 text-[11px] text-muted-foreground">
              Hiệu suất đội AI: <span className="font-semibold text-foreground">{formatRoiPct(roiPct)}</span>
            </p>
          </CardContent>
        </Card>
      </div>

      {/* 2. Hybrid Split Canvas: Left = Two-Way Statement & Ledger | Right = Conversational Accountant */}
      <div className="grid gap-4 @3xl/main:grid-cols-12">
        {/* LEFT PANE (7 cols): Sổ Sao Kê & Dòng Tiền 2 Chiều + Import/Export CSV */}
        <Card className="py-4 @3xl/main:col-span-7" data-testid="finance-statement-ledger-card">
          <CardHeader className="flex flex-row flex-wrap items-start justify-between gap-2 pb-3">
            <div>
              <CardTitle className="flex items-center gap-1.5 text-sm font-semibold">
                <FileSpreadsheet className="size-4 text-primary" aria-hidden="true" />
                Sổ sao kê và đối soát dòng tiền
              </CardTitle>
              <CardDescription className="mt-0.5 text-xs">
                Minh bạch từng khoản thu, chi, tiền cọc và giao dịch thiếu mã đơn. Bấm vào dòng bất
                kỳ để điều chỉnh hoặc trao đổi với Kế toán.
              </CardDescription>
            </div>

            <div className="flex flex-wrap items-center gap-1.5">
              <Button
                type="button"
                variant="outline"
                size="sm"
                className="h-8 gap-1.5 text-xs"
                data-testid="finance-import-csv-btn"
                onClick={() => setCsvModalOpen(true)}
              >
                <Upload className="size-3.5" aria-hidden="true" />
                Nhập sao kê CSV
              </Button>
              <Button
                asChild
                variant="outline"
                size="sm"
                className="h-8 gap-1.5 text-xs"
                data-testid="finance-export-csv-btn"
              >
                <a href="/api/v4/finance/statement/export.csv" download="so-doi-soat-dong-tien.csv">
                  <Download className="size-3.5" aria-hidden="true" />
                  Xuất Excel / CSV
                </a>
              </Button>
            </div>
          </CardHeader>

          <CardContent className="space-y-4">
            <Tabs defaultValue="all_ledger" className="space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <TabsList className="flex h-auto flex-wrap justify-start gap-1 p-1">
                  <TabsTrigger value="all_ledger" className="text-xs">
                    Tất cả ({allLedgerEntries.length})
                  </TabsTrigger>
                  <TabsTrigger value="unmatched" className="gap-1 text-xs">
                    Chờ khớp sao kê
                    {unmatchedCount > 0 ? (
                      <Badge variant="destructive" className="px-1.5 py-0 text-[10px]">
                        {unmatchedCount}
                      </Badge>
                    ) : (
                      <span>(0)</span>
                    )}
                  </TabsTrigger>
                  <TabsTrigger value="orders" className="text-xs">
                    Đơn VietQR ({filteredOrders.length})
                  </TabsTrigger>
                  <TabsTrigger value="costs" className="text-xs">
                    Phiếu chi ({filteredCosts.length})
                  </TabsTrigger>
                  <TabsTrigger value="audit_log" className="gap-1 text-xs">
                    <History className="size-3" aria-hidden="true" />
                    Vết điều chỉnh ({filteredAdjustments.length})
                  </TabsTrigger>
                </TabsList>

                <div className="relative w-full sm:w-72">
                  <Search className="pointer-events-none absolute top-2 left-2.5 size-3.5 text-muted-foreground" />
                  <Input
                    value={ledgerSearch}
                    onChange={(e) => setLedgerSearch(e.target.value)}
                    placeholder="Lọc mã chứng từ, khách, nội dung..."
                    className="h-7 pl-8 text-xs"
                    data-testid="finance-ledger-search"
                  />
                </div>
              </div>

              {/* Tab: Tất cả dòng tiền */}
              <TabsContent value="all_ledger" className="space-y-2.5">
                {allLedgerEntries.length === 0 ? (
                  <div className="rounded-xl border border-dashed p-6 text-center text-xs text-muted-foreground">
                    {normLedgerQuery
                      ? 'Không có bút toán nào khớp từ khóa lọc.'
                      : 'Chưa có bút toán thu chi nào. Bạn có thể tạo mã VietQR, ghi khoản chi hoặc bấm "Nhập sao kê CSV" để đối soát tự động.'}
                  </div>
                ) : (
                  <div className="max-h-104 space-y-2 overflow-y-auto pr-1">
                    {allLedgerPage.pageItems.map((entry) => {
                      if (entry.kind === 'statement') {
                        const stmt = entry.stmt;
                        const isUnmatched = stmt.reconcile_status === 'unmatched';
                        return (
                          <div
                            key={stmt.ref}
                            data-testid={`ledger-row-${stmt.ref}`}
                            className={cn(
                              'flex flex-wrap items-center justify-between gap-2 rounded-lg border p-2.5 text-xs',
                              isUnmatched
                                ? 'border-amber-500/40 bg-amber-500/8'
                                : 'bg-card',
                            )}
                          >
                            <div className="min-w-0 flex-1 space-y-0.5">
                              <div className="flex flex-wrap items-center gap-1.5">
                                <ArrowDownLeft
                                  className={cn(
                                    'size-3.5 shrink-0',
                                    isUnmatched ? 'text-amber-500' : 'text-emerald-500',
                                  )}
                                />
                                <span className="font-mono text-[11px] font-semibold">
                                  {stmt.ref}
                                </span>
                                <Badge
                                  variant="outline"
                                  className={cn(
                                    'text-[10px]',
                                    isUnmatched &&
                                      'border-amber-500/50 text-amber-700 dark:text-amber-300',
                                  )}
                                >
                                  {isUnmatched
                                    ? 'Sao kê chờ khớp'
                                    : stmt.reconcile_status === 'ignored'
                                      ? 'Đã bỏ qua'
                                      : `Đã khớp ${stmt.matched_order_code ?? ''}`.trim()}
                                </Badge>
                                <span className="text-[11px] text-muted-foreground">
                                  {stmt.tx_date} · {stmt.bank_code}
                                </span>
                              </div>
                              <div className="font-medium wrap-break-word text-foreground">
                                {stmt.description}
                              </div>
                              {stmt.accountant_note ? (
                                <div className="text-[11px] wrap-break-word text-muted-foreground">
                                  {stmt.accountant_note}
                                </div>
                              ) : null}
                            </div>
                            <div className="flex flex-wrap items-center gap-2">
                              <span
                                className={cn(
                                  'font-bold tabular-nums',
                                  stmt.direction === 'out'
                                    ? 'text-rose-600 dark:text-rose-400'
                                    : 'text-emerald-600 dark:text-emerald-400',
                                )}
                              >
                                {stmt.direction === 'out' ? '-' : '+'}
                                {formatVnd(stmt.amount_vnd)}
                              </span>
                              {isUnmatched ? (
                                <Button
                                  type="button"
                                  variant="outline"
                                  size="sm"
                                  className="h-7 gap-1 px-2 text-[11px]"
                                  onClick={() =>
                                    openQuickAdjust({
                                      kind: 'statement',
                                      ref: stmt.ref,
                                      label: stmt.description,
                                      amountVnd: stmt.amount_vnd,
                                    })
                                  }
                                >
                                  <Link2 className="size-3" />
                                  Khớp đơn
                                </Button>
                              ) : null}
                              <Button
                                type="button"
                                variant="ghost"
                                size="sm"
                                className="h-7 px-2 text-[11px]"
                                onClick={() =>
                                  pinTargetToChat({
                                    kind: 'statement',
                                    ref: stmt.ref,
                                    label: stmt.description,
                                    amountVnd: stmt.amount_vnd,
                                  })
                                }
                              >
                                Nhắn Kế toán
                              </Button>
                            </div>
                          </div>
                        );
                      }

                      if (entry.kind === 'order') {
                        const ord = entry.ord;
                        const isPaid = ord.payment_status === 'paid_verified';
                        const isPartial = ord.payment_status === 'partial_deposit';
                        const isVoid = ord.payment_status === 'voided';
                        return (
                          <div
                            key={ord.order_code}
                            data-testid={`ledger-row-${ord.order_code}`}
                            className={cn(
                              'flex flex-wrap items-center justify-between gap-2 rounded-lg border bg-card p-2.5 text-xs',
                              isVoid && 'opacity-55',
                            )}
                          >
                            <div className="min-w-0 flex-1 space-y-0.5">
                              <div className="flex flex-wrap items-center gap-1.5">
                                <QrCode className="size-3.5 shrink-0 text-primary" />
                                <span className="font-mono text-[11px] font-semibold">
                                  {ord.order_code}
                                </span>
                                <Badge
                                  variant={isPaid ? 'default' : isPartial ? 'secondary' : 'outline'}
                                  className="text-[10px]"
                                >
                                  {isPaid
                                    ? 'Đã thu đủ'
                                    : isPartial
                                      ? `Đã cọc ${formatVnd(ord.paid_amount_vnd)}`
                                      : isVoid
                                        ? 'Đã hủy'
                                        : 'Chờ khách chuyển'}
                                </Badge>
                                {ord.customer_name ? (
                                  <span className="text-[11px] text-muted-foreground">
                                    · {ord.customer_name}
                                  </span>
                                ) : null}
                              </div>
                              <div
                                className={cn(
                                  'font-medium wrap-break-word text-foreground',
                                  isVoid && 'line-through',
                                )}
                              >
                                {ord.product_name}
                              </div>
                              {ord.accountant_note ? (
                                <div className="text-[11px] wrap-break-word text-muted-foreground">
                                  {ord.accountant_note}
                                </div>
                              ) : null}
                            </div>
                            <div className="flex items-center gap-1.5">
                              <span
                                className={cn(
                                  'font-bold tabular-nums',
                                  isPaid
                                    ? 'text-emerald-600 dark:text-emerald-400'
                                    : 'text-muted-foreground',
                                  isVoid && 'line-through',
                                )}
                              >
                                {formatVnd(ord.amount_vnd)}
                              </span>
                              {!isVoid ? (
                                <Button
                                  type="button"
                                  variant="ghost"
                                  size="sm"
                                  className="h-7 gap-1 px-2 text-[11px]"
                                  onClick={() =>
                                    pinTargetToChat({
                                      kind: 'order',
                                      ref: ord.order_code,
                                      label: ord.product_name,
                                      amountVnd: ord.amount_vnd,
                                    })
                                  }
                                >
                                  <MessageSquareText className="size-3" />
                                  Trao đổi
                                </Button>
                              ) : null}
                            </div>
                          </div>
                        );
                      }

                      const c = entry.cost;
                      const isVoid = c.status === 'voided';
                      return (
                        <div
                          key={c.ref}
                          data-testid={`ledger-row-${c.ref}`}
                          className={cn(
                            'flex flex-wrap items-center justify-between gap-2 rounded-lg border bg-card p-2.5 text-xs',
                            isVoid && 'opacity-55',
                          )}
                        >
                          <div className="min-w-0 flex-1 space-y-0.5">
                            <div className="flex flex-wrap items-center gap-1.5">
                              <ArrowUpRight className="size-3.5 shrink-0 text-rose-500" />
                              <span className="font-mono text-[11px] font-semibold">{c.ref}</span>
                              <Badge variant="secondary" className="text-[10px]">
                                {c.cost_group}
                              </Badge>
                              <span className="text-[11px] text-muted-foreground">{c.cost_date}</span>
                              {isVoid ? (
                                <Badge variant="outline" className="text-[10px]">
                                  Đã hủy bút toán
                                </Badge>
                              ) : null}
                            </div>
                            <div
                              className={cn(
                                'font-medium wrap-break-word text-foreground',
                                isVoid && 'line-through',
                              )}
                            >
                              {c.title}
                            </div>
                            {c.accountant_note ? (
                              <div className="text-[11px] wrap-break-word text-primary/90">
                                {c.accountant_note}
                              </div>
                            ) : null}
                          </div>
                          <div className="flex flex-wrap items-center gap-1.5">
                            <span
                              className={cn(
                                'font-bold tabular-nums text-rose-600 dark:text-rose-400',
                                isVoid && 'line-through text-muted-foreground',
                              )}
                            >
                              -{formatVnd(c.amount_vnd)}
                            </span>
                            {!isVoid ? (
                              <>
                                <Button
                                  type="button"
                                  variant="outline"
                                  size="sm"
                                  className="h-7 gap-1 px-2 text-[11px]"
                                  data-testid={`btn-adjust-${c.ref}`}
                                  onClick={() =>
                                    openQuickAdjust({
                                      kind: 'cost',
                                      ref: c.ref,
                                      label: c.title,
                                      amountVnd: c.amount_vnd,
                                    })
                                  }
                                >
                                  <PencilLine className="size-3" />
                                  Điều chỉnh
                                </Button>
                                <Button
                                  type="button"
                                  variant="ghost"
                                  size="sm"
                                  className="h-7 px-2 text-[11px]"
                                  onClick={() =>
                                    pinTargetToChat({
                                      kind: 'cost',
                                      ref: c.ref,
                                      label: c.title,
                                      amountVnd: c.amount_vnd,
                                    })
                                  }
                                >
                                  Nhắn Kế toán
                                </Button>
                              </>
                            ) : null}
                          </div>
                        </div>
                      );
                    })}
                  </div>
                )}

                <PaginationBar
                  page={allLedgerPage.page}
                  totalPages={allLedgerPage.totalPages}
                  totalItems={allLedgerPage.totalItems}
                  rangeStart={allLedgerPage.rangeStart}
                  rangeEnd={allLedgerPage.rangeEnd}
                  pageSize={allLedgerPage.pageSize}
                  pageSizeOptions={[8, 16, 32]}
                  unitLabel="bút toán"
                  testId="finance-all-ledger-pagination"
                  onPageChange={allLedgerPage.setPage}
                  onPageSizeChange={allLedgerPage.setPageSize}
                />
              </TabsContent>

              {/* Tab: Chờ khớp sao kê */}
              <TabsContent value="unmatched" className="space-y-2.5">
                {filteredUnmatched.length === 0 ? (
                  <div className="rounded-xl border border-dashed p-6 text-center text-xs text-muted-foreground">
                    {normLedgerQuery
                      ? 'Không có dòng sao kê chờ khớp nào trùng từ khóa.'
                      : 'Tuyệt vời — không có dòng sao kê ngân hàng nào bị treo chưa khớp mã đơn.'}
                  </div>
                ) : (
                  <div className="max-h-104 space-y-2 overflow-y-auto pr-1">
                    {unmatchedPage.pageItems.map((stmt) => (
                      <div
                        key={stmt.ref}
                        className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-amber-500/40 bg-amber-500/8 p-3 text-xs"
                      >
                        <div className="min-w-0 flex-1 space-y-0.5">
                          <div className="font-semibold wrap-break-word">
                            {stmt.ref} · {stmt.description}
                          </div>
                          <div className="text-[11px] wrap-break-word text-muted-foreground">
                            {stmt.tx_date} · Ngân hàng {stmt.bank_code}{' '}
                            {stmt.accountant_note ? `· ${stmt.accountant_note}` : ''}
                          </div>
                        </div>
                        <div className="flex items-center gap-2">
                          <span className="font-bold tabular-nums text-emerald-600 dark:text-emerald-400">
                            +{formatVnd(stmt.amount_vnd)}
                          </span>
                          <Button
                            type="button"
                            size="sm"
                            className="h-7 gap-1 text-xs"
                            onClick={() =>
                              openQuickAdjust({
                                kind: 'statement',
                                ref: stmt.ref,
                                label: stmt.description,
                                amountVnd: stmt.amount_vnd,
                              })
                            }
                          >
                            <Link2 className="size-3" />
                            Khớp vào đơn
                          </Button>
                        </div>
                      </div>
                    ))}
                  </div>
                )}

                <PaginationBar
                  page={unmatchedPage.page}
                  totalPages={unmatchedPage.totalPages}
                  totalItems={unmatchedPage.totalItems}
                  rangeStart={unmatchedPage.rangeStart}
                  rangeEnd={unmatchedPage.rangeEnd}
                  pageSize={unmatchedPage.pageSize}
                  pageSizeOptions={[8, 16, 32]}
                  unitLabel="sao kê"
                  testId="finance-unmatched-pagination"
                  onPageChange={unmatchedPage.setPage}
                  onPageSizeChange={unmatchedPage.setPageSize}
                />
              </TabsContent>

              {/* Tab: Đơn VietQR */}
              <TabsContent value="orders" className="space-y-2.5">
                {filteredOrders.length === 0 ? (
                  <div className="rounded-xl border border-dashed p-6 text-center text-xs text-muted-foreground">
                    {normLedgerQuery
                      ? 'Không có đơn VietQR nào trùng từ khóa.'
                      : 'Chưa có mã đơn VietQR nào được tạo.'}
                  </div>
                ) : (
                  <div className="max-h-104 space-y-2 overflow-y-auto pr-1">
                    {ordersPage.pageItems.map((ord) => (
                      <div
                        key={ord.order_code}
                        className="flex flex-wrap items-center justify-between gap-2 rounded-lg border bg-card p-2.5 text-xs"
                      >
                        <div className="min-w-0 flex-1">
                          <div className="font-semibold wrap-break-word">
                            {ord.order_code} · {ord.product_name}
                          </div>
                          <div className="text-[11px] wrap-break-word text-muted-foreground">
                            Khách: {ord.customer_name || 'Khách lẻ'} · Đã thu:{' '}
                            {formatVnd(ord.paid_amount_vnd)} / {formatVnd(ord.amount_vnd)}
                          </div>
                        </div>
                        <Button
                          type="button"
                          variant="outline"
                          size="sm"
                          className="h-7 shrink-0 text-[11px]"
                          onClick={() =>
                            openQuickAdjust({
                              kind: 'order',
                              ref: ord.order_code,
                              label: ord.product_name,
                              amountVnd: ord.amount_vnd,
                            })
                          }
                        >
                          Điều chỉnh
                        </Button>
                      </div>
                    ))}
                  </div>
                )}

                <PaginationBar
                  page={ordersPage.page}
                  totalPages={ordersPage.totalPages}
                  totalItems={ordersPage.totalItems}
                  rangeStart={ordersPage.rangeStart}
                  rangeEnd={ordersPage.rangeEnd}
                  pageSize={ordersPage.pageSize}
                  pageSizeOptions={[8, 16, 32]}
                  unitLabel="đơn"
                  testId="finance-orders-pagination"
                  onPageChange={ordersPage.setPage}
                  onPageSizeChange={ordersPage.setPageSize}
                />
              </TabsContent>

              {/* Tab: Phiếu chi */}
              <TabsContent value="costs" className="space-y-2.5">
                {filteredCosts.length === 0 ? (
                  <div className="rounded-xl border border-dashed p-6 text-center text-xs text-muted-foreground">
                    {normLedgerQuery
                      ? 'Không có khoản chi nào trùng từ khóa.'
                      : 'Chưa có khoản chi nào được ghi nhận.'}
                  </div>
                ) : (
                  <div className="max-h-104 space-y-2 overflow-y-auto pr-1">
                    {costsPage.pageItems.map((c) => (
                      <div
                        key={c.ref}
                        className={cn(
                          'flex flex-wrap items-center justify-between gap-2 rounded-lg border bg-card p-2.5 text-xs',
                          c.status === 'voided' && 'opacity-55',
                        )}
                      >
                        <div className="min-w-0 flex-1">
                          <div
                            className={cn(
                              'font-semibold wrap-break-word',
                              c.status === 'voided' && 'line-through',
                            )}
                          >
                            {c.ref} · {c.title} ({c.cost_group})
                          </div>
                          <div className="text-[11px] wrap-break-word text-muted-foreground">
                            {c.cost_date} {c.accountant_note ? `· ${c.accountant_note}` : ''}
                          </div>
                        </div>
                        <div className="flex items-center gap-2">
                          <span className="font-bold tabular-nums text-rose-600 dark:text-rose-400">
                            -{formatVnd(c.amount_vnd)}
                          </span>
                          {c.status !== 'voided' ? (
                            <Button
                              type="button"
                              variant="outline"
                              size="sm"
                              className="h-7 shrink-0 text-[11px]"
                              onClick={() =>
                                openQuickAdjust({
                                  kind: 'cost',
                                  ref: c.ref,
                                  label: c.title,
                                  amountVnd: c.amount_vnd,
                                })
                              }
                            >
                              Sửa / Hủy
                            </Button>
                          ) : null}
                        </div>
                      </div>
                    ))}
                  </div>
                )}

                <PaginationBar
                  page={costsPage.page}
                  totalPages={costsPage.totalPages}
                  totalItems={costsPage.totalItems}
                  rangeStart={costsPage.rangeStart}
                  rangeEnd={costsPage.rangeEnd}
                  pageSize={costsPage.pageSize}
                  pageSizeOptions={[8, 16, 32]}
                  unitLabel="phiếu chi"
                  testId="finance-costs-pagination"
                  onPageChange={costsPage.setPage}
                  onPageSizeChange={costsPage.setPageSize}
                />
              </TabsContent>

              {/* Tab: Vết kiểm toán điều chỉnh */}
              <TabsContent value="audit_log" className="space-y-2.5">
                {filteredAdjustments.length === 0 ? (
                  <div className="rounded-xl border border-dashed p-6 text-center text-xs text-muted-foreground">
                    {normLedgerQuery
                      ? 'Không có bút toán kiểm toán nào trùng từ khóa.'
                      : 'Chưa phát sinh bút toán điều chỉnh nào. Mọi thao tác sửa số tiền hoặc khớp sao kê thủ công đều lưu dấu vết vĩnh viễn tại đây.'}
                  </div>
                ) : (
                  <div className="max-h-104 space-y-2 overflow-y-auto pr-1">
                    {auditPage.pageItems.map((adj) => (
                      <div key={adj.id} className="rounded-lg border bg-muted/20 p-2.5 text-xs">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <span className="font-semibold text-foreground">
                            #{adj.id} · Chứng từ {adj.target_ref} ({adj.actor_name})
                          </span>
                          <span className="text-[11px] text-muted-foreground">
                            {adj.created_at.slice(0, 16).replace('T', ' ')}
                          </span>
                        </div>
                        <p className="mt-1 wrap-break-word text-muted-foreground">
                          Lý do: {adj.reason}
                        </p>
                      </div>
                    ))}
                  </div>
                )}

                <PaginationBar
                  page={auditPage.page}
                  totalPages={auditPage.totalPages}
                  totalItems={auditPage.totalItems}
                  rangeStart={auditPage.rangeStart}
                  rangeEnd={auditPage.rangeEnd}
                  pageSize={auditPage.pageSize}
                  pageSizeOptions={[8, 16, 32]}
                  unitLabel="vết kiểm toán"
                  testId="finance-audit-pagination"
                  onPageChange={auditPage.setPage}
                  onPageSizeChange={auditPage.setPageSize}
                />
              </TabsContent>
            </Tabs>

            {/* Compact Cashflow Chart right underneath the live ledger */}
            <div className="rounded-xl border bg-muted/15 p-3">
              <div className="mb-2 flex items-center justify-between text-xs">
                <span className="font-semibold text-foreground">
                  Biểu Đồ Đối Soát Dòng Tiền Thực (22:00)
                </span>
                <span className="text-[11px] text-muted-foreground">
                  Tự động cập nhật khi khớp sao kê hoặc điều chỉnh chi phí
                </span>
              </div>
              <div className="h-36 w-full">
                <ResponsiveContainer
                  width="100%"
                  height="100%"
                  initialDimension={{ width: 520, height: 176 }}
                >
                  <BarChart
                    data={financeBars}
                    margin={{ top: 6, right: 12, left: 4, bottom: 0 }}
                  >
                    <CartesianGrid
                      strokeDasharray="3 3"
                      vertical={false}
                      stroke="var(--border)"
                    />
                    <XAxis
                      dataKey="label"
                      tickLine={false}
                      axisLine={false}
                      fontSize={11.5}
                      tick={{ fill: 'var(--muted-foreground)' }}
                    />
                    <YAxis
                      width={58}
                      tickLine={false}
                      axisLine={false}
                      fontSize={11}
                      tick={{ fill: 'var(--muted-foreground)' }}
                      tickFormatter={formatCompactVndAxis}
                    />
                    <Tooltip
                      content={<FinanceChartTooltip />}
                      cursor={{ fill: 'var(--muted)', fillOpacity: 0.16, stroke: 'none' }}
                    />
                    <Bar dataKey="soTien" radius={[6, 6, 0, 0]} maxBarSize={64}>
                      {financeBars.map((entry, idx) => (
                        <Cell key={idx} fill={entry.fill} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* RIGHT PANE (5 cols): Conversational Accountant & Deterministic Preview Cards */}
        <Card
          className="flex flex-col justify-between py-4 @3xl/main:col-span-5"
          data-testid="finance-accountant-chat-card"
        >
          <CardHeader className="space-y-2 pb-2">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <CardTitle className="flex items-center gap-1.5 text-sm font-semibold">
                <Bot className="size-4 text-primary" aria-hidden="true" />
                Trao đổi với kế toán
              </CardTitle>

              {/* Role Switcher: Owner <-> Human Accountant */}
              <div
                role="group"
                aria-label="Vai trò người trao đổi"
                className="inline-flex rounded-lg border bg-muted/40 p-0.5 text-[11px]"
              >
                <button
                  type="button"
                  onClick={() => setSenderRole('owner')}
                  className={cn(
                    'rounded-md px-2 py-0.5 font-medium transition-colors',
                    senderRole === 'owner'
                      ? 'bg-primary text-primary-foreground'
                      : 'text-muted-foreground hover:text-foreground',
                  )}
                >
                  Chủ DN
                </button>
                <button
                  type="button"
                  onClick={() => setSenderRole('accountant_human')}
                  className={cn(
                    'inline-flex items-center gap-1 rounded-md px-2 py-0.5 font-medium transition-colors',
                    senderRole === 'accountant_human'
                      ? 'bg-primary text-primary-foreground'
                      : 'text-muted-foreground hover:text-foreground',
                  )}
                >
                  <UserCheck className="size-3" />
                  Kế toán viên
                </button>
              </div>
            </div>

            <CardDescription className="text-xs">
              Trực tiếp ra lệnh sửa khoản chi nhập nhầm, khớp tiền cọc thiếu mã đơn, hoặc để lại ghi
              chú kiểm toán. Mọi thay đổi số tiền đều hiện Phiếu xem trước để bạn duyệt.
            </CardDescription>

            {senderRole === 'accountant_human' ? (
              <Input
                value={accountantName}
                onChange={(e) => setAccountantName(e.target.value)}
                placeholder="Tên kế toán viên (VD: Kế toán Lan)..."
                className="h-7 text-xs"
              />
            ) : null}
          </CardHeader>

          <CardContent className="flex flex-1 flex-col justify-between gap-3">
            {/* Message Stream */}
            <div
              className="max-h-72 min-h-52 space-y-2.5 overflow-y-auto rounded-xl border bg-muted/20 p-3"
              data-testid="finance-accountant-messages"
            >
              {messages.map((m) => {
                const isAi = m.sender_role === 'so-lieu';
                const isHumanAcc = m.sender_role === 'accountant_human';
                return (
                  <div
                    key={m.id}
                    className={cn(
                      'rounded-xl border p-2.5 text-xs',
                      isAi
                        ? 'border-border bg-card text-foreground'
                        : isHumanAcc
                          ? 'ml-4 border-amber-500/35 bg-amber-500/10 text-foreground'
                          : 'ml-6 border-primary/35 bg-primary/10 text-foreground',
                    )}
                  >
                    <div className="mb-1 flex items-center justify-between gap-2">
                      <span className="font-semibold text-primary">
                        {m.sender_name}
                      </span>
                      {m.linked_ref ? (
                        <Badge variant="outline" className="font-mono text-[10px]">
                          {m.linked_ref}
                        </Badge>
                      ) : null}
                    </div>
                    <p className="leading-relaxed whitespace-pre-line">{m.message_text}</p>

                    {/* Deterministic Adjustment Preview Card */}
                    {m.proposal ? (
                      <div
                        className="mt-2.5 space-y-2 rounded-lg border border-primary/35 bg-background/90 p-2.5"
                        data-testid={`accountant-proposal-${m.id}`}
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-semibold text-foreground">
                            {m.proposal.title}
                          </span>
                          <Badge
                            variant={
                              m.proposal_status === 'applied'
                                ? 'default'
                                : m.proposal_status === 'rejected'
                                  ? 'outline'
                                  : 'secondary'
                            }
                            className="text-[10px]"
                          >
                            {m.proposal_status === 'applied'
                              ? 'Đã ghi sổ'
                              : m.proposal_status === 'rejected'
                                ? 'Đã bỏ qua'
                                : 'Chờ xác nhận'}
                          </Badge>
                        </div>

                        <div className="space-y-1 rounded-md border bg-muted/30 p-2 text-[11px]">
                          <div className="text-muted-foreground">{m.proposal.before_summary}</div>
                          <div className="flex items-center gap-1 font-semibold text-emerald-600 dark:text-emerald-400">
                            <ArrowRight className="size-3 shrink-0" />
                            <span>{m.proposal.after_summary}</span>
                          </div>
                        </div>

                        {m.proposal_status === 'pending' ? (
                          <div className="flex items-center gap-2 pt-0.5">
                            <Button
                              type="button"
                              size="sm"
                              disabled={busy}
                              className="h-7 gap-1 text-xs"
                              data-testid={`btn-confirm-proposal-${m.id}`}
                              onClick={() => void handleResolveProposal(m, 'apply')}
                            >
                              <CheckCircle2 className="size-3.5" />
                              Xác nhận ghi sổ
                            </Button>
                            <Button
                              type="button"
                              variant="ghost"
                              size="sm"
                              disabled={busy}
                              className="h-7 text-xs"
                              onClick={() => void handleResolveProposal(m, 'reject')}
                            >
                              Bỏ qua
                            </Button>
                          </div>
                        ) : null}
                      </div>
                    ) : null}
                  </div>
                );
              })}
            </div>

            {/* Pinned Target + 1-Tap Prompt Chips + Input */}
            <div className="space-y-2">
              {linkedTarget ? (
                <div className="flex items-center justify-between gap-2 rounded-lg border border-primary/35 bg-primary/8 px-2.5 py-1.5 text-[11px]">
                  <span className="truncate font-medium">
                    Đang chọn: <strong>{linkedTarget.ref}</strong> · {linkedTarget.label} (
                    {formatVnd(linkedTarget.amountVnd)})
                  </span>
                  <button
                    type="button"
                    onClick={() => setLinkedTarget(null)}
                    className="rounded p-0.5 hover:bg-primary/15"
                    aria-label="Bỏ chọn chứng từ"
                  >
                    <X className="size-3.5" />
                  </button>
                </div>
              ) : null}

              <div className="flex flex-wrap gap-1">
                {quickChatChips.map((chip) => (
                  <button
                    key={chip}
                    type="button"
                    disabled={busy}
                    onClick={() => void handleSendAccountantMessage(chip)}
                    className="rounded-md border bg-muted/40 px-2 py-1 text-left text-[11px] text-muted-foreground transition-colors hover:border-primary/45 hover:text-foreground"
                  >
                    {chip}
                  </button>
                ))}
              </div>

              <div className="flex items-center gap-1.5">
                <Input
                  value={chatInput}
                  onChange={(e) => setChatInput(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' && !e.shiftKey) {
                      e.preventDefault();
                      void handleSendAccountantMessage();
                    }
                  }}
                  placeholder="Nhắn Kế toán sửa khoản chi, khớp sao kê hoặc hỏi dòng tiền..."
                  className="h-9 text-xs"
                  data-testid="finance-accountant-input"
                />
                <Button
                  type="button"
                  size="sm"
                  disabled={busy || !chatInput.trim()}
                  className="h-9 shrink-0 gap-1 px-3"
                  data-testid="finance-accountant-send-btn"
                  onClick={() => void handleSendAccountantMessage()}
                >
                  <Send className="size-3.5" />
                  Gửi
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* 3. Create VietQR Order & Record Expense Row */}
      <div className="grid gap-4 @3xl/main:grid-cols-2">
        <Card className="py-4">
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-semibold">
              Tạo mã VietQR cho khách
            </CardTitle>
            <CardDescription className="text-xs">
              Sinh mã QR kèm nội dung chuyển khoản định danh để SePay tự động khớp đơn 24/7
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-2.5">
            <div className="grid gap-2 @sm/main:grid-cols-2">
              <div className="space-y-1">
                <Label className="text-xs">Tên khách hàng</Label>
                <Input
                  value={customerName}
                  onChange={(e) => setCustomerName(e.target.value)}
                  placeholder="VD: Anh Minh - Đà Nẵng"
                  className="h-8 text-xs"
                />
              </div>
              <div className="space-y-1">
                <Label className="text-xs">Sản phẩm / Gói dịch vụ</Label>
                <Input
                  value={productName}
                  onChange={(e) => setProductName(e.target.value)}
                  className="h-8 text-xs"
                />
              </div>
            </div>

            <div className="space-y-1.5">
              <div className="flex items-center justify-between gap-2">
                <Label className="text-xs">Số tiền thu khách</Label>
                <span className="text-xs font-semibold tabular-nums text-emerald-600 dark:text-emerald-400">
                  {formatVnd(Number(orderAmount) || 0)}
                </span>
              </div>
              <Input
                type="number"
                value={orderAmount}
                onChange={(e) => setOrderAmount(e.target.value)}
                className="h-8 text-xs"
              />
              <div className="flex flex-wrap gap-1">
                {ORDER_AMOUNT_CHIPS.map((c) => (
                  <button
                    key={c.value}
                    type="button"
                    onClick={() => setOrderAmount(c.value)}
                    className="rounded border bg-muted/40 px-2 py-0.5 text-[10px] text-muted-foreground transition-colors hover:border-primary/40 hover:text-foreground"
                  >
                    {c.label}
                  </button>
                ))}
              </div>
            </div>

            <Button
              type="button"
              size="sm"
              className="w-full"
              disabled={busy || !productName.trim()}
              onClick={() => void handleCreateVietQrOrder()}
            >
              Khởi tạo mã VietQR
            </Button>

            {createdOrderQr ? (
              <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-primary/30 bg-primary/6 p-2.5 text-xs">
                <div className="space-y-0.5">
                  <div className="font-semibold text-foreground">
                    Mã đơn: {createdOrderQr.orderCode}
                  </div>
                  <div className="text-[11px] text-muted-foreground">
                    Nội dung CK tự động khớp: <strong>{createdOrderQr.transferMemo}</strong>
                  </div>
                </div>
                {createdOrderQr.qrImageUrl ? (
                  <img
                    src={createdOrderQr.qrImageUrl}
                    alt={`VietQR ${createdOrderQr.orderCode}`}
                    className="size-20 rounded-md border bg-white p-1 object-contain"
                  />
                ) : null}
              </div>
            ) : null}
          </CardContent>
        </Card>

        <Card className="py-4">
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-semibold">Ghi một khoản chi</CardTitle>
            <CardDescription className="text-xs">
              Chọn hạng mục và nhập số tiền để tính chính xác lợi nhuận ròng cuối ngày
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-2.5">
            <div className="space-y-1">
              <Label className="text-xs">Nhóm chi phí</Label>
              <div className="grid grid-cols-2 gap-1.5 sm:grid-cols-4">
                {COST_GROUP_OPTIONS.map((grp) => {
                  const selected = costGroup === grp;
                  return (
                    <button
                      key={grp}
                      type="button"
                      onClick={() => setCostGroup(grp)}
                      className={cn(
                        'rounded-md border px-2 py-1.5 text-xs font-medium transition-colors',
                        selected
                          ? 'border-primary bg-primary/10 text-primary'
                          : 'bg-background text-muted-foreground hover:bg-muted/60',
                      )}
                    >
                      {grp}
                    </button>
                  );
                })}
              </div>
            </div>

            <div className="space-y-1.5">
              <div className="flex items-center justify-between gap-2">
                <Label className="text-xs">Số tiền đã chi</Label>
                <span className="text-xs font-semibold tabular-nums text-amber-700 dark:text-amber-300">
                  {formatVnd(Number(costAmount) || 0)}
                </span>
              </div>
              <Input
                type="number"
                value={costAmount}
                onChange={(e) => setCostAmount(e.target.value)}
                className="h-8 text-xs"
              />
              <div className="flex flex-wrap gap-1">
                {COST_AMOUNT_CHIPS.map((c) => (
                  <button
                    key={c.value}
                    type="button"
                    onClick={() => setCostAmount(c.value)}
                    className="rounded border bg-muted/40 px-2 py-0.5 text-[10px] text-muted-foreground transition-colors hover:border-primary/40 hover:text-foreground"
                  >
                    {c.label}
                  </button>
                ))}
              </div>
            </div>

            <div className="space-y-1">
              <Label className="text-xs">Nội dung khoản chi</Label>
              <Input
                value={costTitle}
                onChange={(e) => setCostTitle(e.target.value)}
                placeholder="VD: Chạy quảng cáo tin nhắn tuần 1"
                className="h-8 text-xs"
              />
            </div>

            <Button
              type="button"
              variant="outline"
              size="sm"
              className="w-full"
              disabled={busy || !costTitle.trim()}
              onClick={() => void handleRecordCost()}
            >
              Lưu khoản chi
            </Button>
            {costSavedInfo ? (
              <p className="rounded-md border border-emerald-500/30 bg-emerald-500/8 px-2.5 py-1.5 text-xs text-emerald-700 dark:text-emerald-300">
                {costSavedInfo}
              </p>
            ) : null}
          </CardContent>
        </Card>
      </div>

      {/* 4. Model Routing & Safety Audit */}
      <div className="grid gap-4 @2xl/main:grid-cols-2">
        <Card className="py-4">
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-semibold">
              Gợi ý tiết kiệm chi phí AI
            </CardTitle>
            <CardDescription className="text-xs">
              Hệ thống tự theo dõi điểm chất lượng để gợi ý chọn gói AI vừa giỏi vừa tiết kiệm
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-2 text-xs">
            {modelRecs.length === 0 ? (
              <p className="text-muted-foreground">
                Cấu hình bộ não AI hiện tại của các nhân sự đang ở mức tối ưu, chưa cần điều chỉnh.
              </p>
            ) : (
              modelRecs.map((rec) => (
                <div
                  key={`${rec.agent_slug}-${rec.skill_name ?? ''}`}
                  className="flex items-center justify-between gap-2 rounded-lg border bg-muted/20 p-2.5"
                >
                  <div>
                    <div className="font-semibold text-foreground">
                      {formatRoleDisplayName(rec.agent_slug)}
                    </div>
                    <div className="text-muted-foreground">{rec.reason}</div>
                  </div>
                  <Badge variant="outline" className="shrink-0 uppercase">
                    {rec.current_model} → {rec.recommended_model}
                  </Badge>
                </div>
              ))
            )}
          </CardContent>
        </Card>

        <Card className="py-4">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <div>
              <CardTitle className="text-sm font-semibold">
                Kiểm tra bảo mật dữ liệu
              </CardTitle>
              <CardDescription className="text-xs">
                Mật khẩu và khóa kết nối luôn được cất riêng an toàn, không bao giờ lọt vào bản sao
                lưu
              </CardDescription>
            </div>
            <ShieldCheck className="size-4 shrink-0 text-emerald-600" aria-hidden="true" />
          </CardHeader>
          <CardContent className="space-y-1.5 text-xs">
            {(safetyAudit?.checks ?? []).length === 0 ? (
              <p className="text-muted-foreground">
                Toàn bộ dữ liệu doanh nghiệp đang được bảo vệ an toàn trên máy chủ riêng của bạn.
              </p>
            ) : (
              (safetyAudit?.checks ?? []).slice(0, 4).map((c, idx) => (
                <div
                  key={idx}
                  className="flex items-center justify-between rounded border px-2.5 py-1.5"
                >
                  <span>{c.name || c.check_id}</span>
                  <Badge variant={c.passed ? 'default' : 'destructive'}>
                    {c.passed ? 'An toàn' : 'Cần kiểm tra'}
                  </Badge>
                </div>
              ))
            )}
          </CardContent>
        </Card>
      </div>

      {/* Modal 1: Import Bank Statement CSV */}
      <Credenza open={csvModalOpen} onOpenChange={setCsvModalOpen}>
        <CredenzaContent className="sm:max-w-lg">
          <CredenzaHeader>
            <CredenzaTitle>Nhập Sao Kê Ngân Hàng / SePay (.CSV)</CredenzaTitle>
            <CredenzaDescription>
              Hỗ trợ file CSV xuất từ SePay, MB, Vietcombank, Techcombank. Các giao dịch có mã
              Đơn hàng sẽ tự khớp; giao dịch thiếu mã hoặc chuyển cọc sẽ vào mục Chờ khớp để Kế
              toán xử lý.
            </CredenzaDescription>
          </CredenzaHeader>
          <CredenzaBody className="space-y-3">
            <div className="grid gap-2 sm:grid-cols-2">
              <div className="space-y-1">
                <Label className="text-xs">Ngân hàng nguồn</Label>
                <Input
                  value={csvBankCode}
                  onChange={(e) => setCsvBankCode(e.target.value)}
                  placeholder="MB / VCB / TCB / ACB..."
                  className="h-8 text-xs"
                />
              </div>
              <div className="space-y-1">
                <Label className="text-xs">Chọn file .csv từ máy</Label>
                <Input
                  type="file"
                  accept=".csv,text/csv"
                  onChange={(e) => void handleCsvFileUpload(e)}
                  className="h-8 text-xs"
                />
              </div>
            </div>

            <div className="space-y-1">
              <div className="flex items-center justify-between">
                <Label className="text-xs">Hoặc dán nội dung CSV sao kê</Label>
                <button
                  type="button"
                  onClick={() => setCsvText(SAMPLE_BANK_CSV)}
                  className="text-[11px] font-medium text-primary hover:underline"
                >
                  Điền dữ liệu mẫu để thử ngay
                </button>
              </div>
              <Textarea
                rows={5}
                value={csvText}
                onChange={(e) => setCsvText(e.target.value)}
                placeholder="Ngày GD,Mã GD,Tiền vào,Tiền ra,Nội dung..."
                className="font-mono text-xs"
              />
            </div>
          </CredenzaBody>
          <CredenzaFooter>
            <Button type="button" variant="ghost" size="sm" onClick={() => setCsvModalOpen(false)}>
              Đóng
            </Button>
            <Button
              type="button"
              size="sm"
              disabled={busy || !csvText.trim()}
              onClick={() => void handleImportCsv()}
            >
              Nhập &amp; Đối soát tự động
            </Button>
          </CredenzaFooter>
        </CredenzaContent>
      </Credenza>

      {/* Modal 2: Quick Direct Ledger Adjustment / Order Matching */}
      <Credenza
        open={Boolean(quickAdjustTarget)}
        onOpenChange={(open) => {
          if (!open) setQuickAdjustTarget(null);
        }}
      >
        <CredenzaContent className="sm:max-w-md">
          <CredenzaHeader>
            <CredenzaTitle>
              {quickAdjustTarget?.kind === 'statement'
                ? `Khớp Sao Kê ${quickAdjustTarget.ref} Vào Đơn Hàng`
                : `Điều Chỉnh Chứng Từ ${quickAdjustTarget?.ref ?? ''}`}
            </CredenzaTitle>
            <CredenzaDescription>
              Mọi thay đổi đều lưu vết Trước → Sau kèm lý do trong Sổ kiểm toán, không xóa mất dữ
              liệu gốc.
            </CredenzaDescription>
          </CredenzaHeader>

          {quickAdjustTarget ? (
            <CredenzaBody className="space-y-3 text-xs">
              <div className="rounded-lg border bg-muted/30 p-2.5">
                <div className="font-semibold text-foreground">{quickAdjustTarget.label}</div>
                <div className="text-muted-foreground">
                  Số tiền hiện tại: <strong>{formatVnd(quickAdjustTarget.amountVnd)}</strong>
                </div>
              </div>

              {quickAdjustTarget.kind === 'statement' ? (
                <div className="space-y-1.5">
                  <Label className="text-xs">Mã đơn hàng cần ghép (VD: DH261203)</Label>
                  <Input
                    value={quickMatchOrder}
                    onChange={(e) => setQuickMatchOrder(e.target.value)}
                    placeholder="Nhập mã đơn DH..."
                    className="h-8 text-xs"
                  />
                  {openOrders.length > 0 ? (
                    <div className="flex flex-wrap gap-1 pt-0.5">
                      {openOrders.slice(0, 4).map((o) => (
                        <button
                          key={o.order_code}
                          type="button"
                          onClick={() => setQuickMatchOrder(o.order_code)}
                          className="rounded border bg-muted/40 px-2 py-0.5 text-[11px] hover:border-primary"
                        >
                          {o.order_code} · {o.customer_name || o.product_name} (
                          {formatVnd(o.amount_vnd)})
                        </button>
                      ))}
                    </div>
                  ) : null}
                </div>
              ) : (
                <div className="space-y-1.5">
                  <div className="flex items-center justify-between">
                    <Label className="text-xs">Số tiền đúng sau điều chỉnh</Label>
                    <span className="font-semibold text-primary">
                      {formatVnd(Number(quickNewAmount) || 0)}
                    </span>
                  </div>
                  <Input
                    type="number"
                    value={quickNewAmount}
                    onChange={(e) => setQuickNewAmount(e.target.value)}
                    className="h-8 text-xs"
                  />
                </div>
              )}

              <div className="space-y-1">
                <Label className="text-xs">Lý do điều chỉnh / Ghi chú kế toán</Label>
                <Input
                  value={quickReason}
                  onChange={(e) => setQuickReason(e.target.value)}
                  placeholder="VD: Nhập dư một số 0 / Khách chuyển cọc đợt 1..."
                  className="h-8 text-xs"
                />
              </div>
            </CredenzaBody>
          ) : null}

          <CredenzaFooter className="flex flex-wrap justify-between gap-2">
            {quickAdjustTarget?.kind === 'cost' ? (
              <Button
                type="button"
                variant="destructive"
                size="sm"
                disabled={busy}
                onClick={() => void handleSubmitQuickAdjust('void_entry')}
              >
                Hủy bút toán này
              </Button>
            ) : quickAdjustTarget?.kind === 'statement' ? (
              <Button
                type="button"
                variant="outline"
                size="sm"
                disabled={busy}
                onClick={() => void handleSubmitQuickAdjust('ignore_statement')}
              >
                Bỏ qua sao kê này
              </Button>
            ) : null}

            <div className="flex items-center gap-2">
              <Button
                type="button"
                variant="ghost"
                size="sm"
                onClick={() => setQuickAdjustTarget(null)}
              >
                Đóng
              </Button>
              <Button
                type="button"
                size="sm"
                disabled={
                  busy ||
                  (quickAdjustTarget?.kind === 'statement' && !quickMatchOrder.trim())
                }
                onClick={() => void handleSubmitQuickAdjust()}
              >
                Lưu bút toán điều chỉnh
              </Button>
            </div>
          </CredenzaFooter>
        </CredenzaContent>
      </Credenza>
    </div>
  );
}
