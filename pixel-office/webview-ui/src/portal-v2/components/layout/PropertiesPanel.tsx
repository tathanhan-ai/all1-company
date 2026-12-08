// typescript ~5.9 / src/portal-v2/components/layout/PropertiesPanel.tsx / Cột Thuộc tính 320px bên phải (bố cục theo Paperclip PropertiesPanel, MIT)
import { Button } from '@v2/components/ui/button.js';
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
} from '@v2/components/ui/sheet.js';
import { cn } from '@v2/lib/utils.js';
import { X } from 'lucide-react';
import type { ReactNode } from 'react';

const PROPERTIES_PANEL_WIDTH = '320px';

export interface PropertiesPanelProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  title: string;
  /** true: cột cố định cạnh vùng đọc (máy tính); false: ngăn trượt `Sheet` từ phải. */
  docked: boolean;
  children: ReactNode;
}

export function PropertiesPanel({ open, onOpenChange, title, docked, children }: PropertiesPanelProps) {
  if (docked) {
    // Luôn giữ trong DOM để bề rộng trượt mượt; khi đóng thì rộng 0 và không nhận tiêu điểm.
    return (
      <aside
        data-testid="properties-panel"
        aria-label={title}
        aria-hidden={!open}
        inert={!open}
        style={{ width: open ? PROPERTIES_PANEL_WIDTH : '0px' }}
        className={cn(
          'h-full shrink-0 overflow-hidden bg-sidebar text-sidebar-foreground transition-[width] duration-200 ease-out',
          open ? 'border-l' : 'border-l-0',
        )}
      >
        <div className="flex h-full w-[320px] flex-col">
          <div className="flex h-11 shrink-0 items-center justify-between gap-2 border-b px-3">
            <h2 className="truncate text-sm font-semibold">{title}</h2>
            <Button
              type="button"
              variant="ghost"
              size="icon"
              className="size-7"
              data-testid="properties-close-btn"
              title="Đóng cột Thuộc tính"
              aria-label="Đóng cột Thuộc tính"
              onClick={() => onOpenChange(false)}
            >
              <X className="size-3.5" />
            </Button>
          </div>
          <div className="min-h-0 flex-1 overflow-y-auto">{children}</div>
        </div>
      </aside>
    );
  }

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent
        side="right"
        data-testid="properties-sheet"
        className="w-[320px] max-w-[92vw] gap-0 bg-sidebar p-0 text-sidebar-foreground"
      >
        <SheetHeader className="h-11 shrink-0 justify-center border-b px-3 py-0">
          <SheetTitle className="text-sm">{title}</SheetTitle>
          <SheetDescription className="sr-only">
            Thông tin và thao tác của mục đang xem
          </SheetDescription>
        </SheetHeader>
        <div className="min-h-0 flex-1 overflow-y-auto">{children}</div>
      </SheetContent>
    </Sheet>
  );
}
