/** Framework-neutral contracts for the Stage 12B shared mobile primitives. */
import type { ButtonSize, ButtonVariant, FieldState, StatusVariant, MainNavigationKey } from "./tokens";

export interface ButtonContract {
  variant: ButtonVariant;
  size: ButtonSize;
  label: string;
  disabled?: boolean;
  loading?: boolean;
  leadingIcon?: string;
  trailingIcon?: string;
  accessibilityHint?: string;
}

export interface TextFieldContract {
  label: string;
  value: string;
  placeholder?: string;
  helperText?: string;
  errorText?: string;
  state?: FieldState;
  required?: boolean;
  secureTextEntry?: boolean;
  keyboardType?: "default" | "email-address" | "number-pad" | "decimal-pad" | "phone-pad";
  accessibilityHint?: string;
}

export interface CardContract {
  padding?: "compact" | "standard" | "comfortable";
  emphasis?: "default" | "interactive" | "selected";
  accessibilityLabel?: string;
}

export interface HeaderContract {
  title: string;
  subtitle?: string;
  leadingActionLabel?: string;
  trailingActionLabel?: string;
  showBackAction?: boolean;
}

export interface StatusBadgeContract {
  label: string;
  variant: StatusVariant;
  icon?: string;
}

export interface NavigationDestinationContract {
  key: MainNavigationKey;
  label: string;
  icon: string;
  accessibilityLabel: string;
  visible: boolean;
  badgeCount?: number;
}

export interface ModalSheetContract {
  title: string;
  dismissible: boolean;
  showHandle: boolean;
  accessibilityLabel: string;
}

export interface FeedbackStateContract {
  title: string;
  description: string;
  actionLabel?: string;
  actionKind?: "retry" | "sign-in" | "open-settings" | "dismiss";
  status: "loading" | "empty" | "error" | "offline";
}
