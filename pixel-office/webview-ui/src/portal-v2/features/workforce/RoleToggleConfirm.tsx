// Confirm before a role joins or leaves the team (switch on the staff page, "Bật vai" on the org chart).
import { Button } from '@v2/components/ui/button.js';
import {
  Credenza,
  CredenzaContent,
  CredenzaDescription,
  CredenzaFooter,
  CredenzaHeader,
  CredenzaTitle,
} from '@v2/components/ui/credenza.js';
import { Loader2 } from 'lucide-react';

import { roleToggleCopy } from './roleToggleCopy.js';

export interface RoleToggleRequest {
  slug: string;
  name: string;
  nextActive: boolean;
}

export function RoleToggleConfirm({
  request,
  busy = false,
  renderInlineForSsr = false,
  onConfirm,
  onCancel,
}: {
  request: RoleToggleRequest | null;
  busy?: boolean;
  renderInlineForSsr?: boolean;
  onConfirm: (request: RoleToggleRequest) => void;
  onCancel: () => void;
}) {
  const copy = request ? roleToggleCopy(request.name, request.nextActive) : null;
  return (
    <Credenza
      open={Boolean(request)}
      onOpenChange={(open) => {
        if (!open) onCancel();
      }}
      renderInlineForSsr={renderInlineForSsr}
    >
      <CredenzaContent className="sm:max-w-md" data-testid="v2-role-toggle-confirm">
        {copy && request ? (
          <>
            <CredenzaHeader>
              <CredenzaTitle>{copy.title}</CredenzaTitle>
              <CredenzaDescription>{copy.body}</CredenzaDescription>
            </CredenzaHeader>
            <CredenzaFooter className="gap-2 sm:justify-end">
              <Button type="button" variant="outline" size="sm" disabled={busy} onClick={onCancel}>
                Huỷ
              </Button>
              <Button
                type="button"
                size="sm"
                variant={request.nextActive ? 'default' : 'destructive'}
                disabled={busy}
                onClick={() => onConfirm(request)}
                data-testid="v2-role-toggle-confirm-btn"
              >
                {busy ? <Loader2 className="size-3.5 animate-spin" /> : null}
                {copy.confirm}
              </Button>
            </CredenzaFooter>
          </>
        ) : null}
      </CredenzaContent>
    </Credenza>
  );
}
