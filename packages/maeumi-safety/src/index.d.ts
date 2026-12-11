export interface CrisisResult {
  isCrisis: boolean;
  matched: string[];
  helpLines: Record<string, string>;
}

export declare const CRISIS_KEYWORDS: readonly string[];
export declare const HELP_LINES: Readonly<Record<string, string>>;
export declare function normalize(message: string): string;
export declare function detectCrisis(message: string | null | undefined): CrisisResult;
