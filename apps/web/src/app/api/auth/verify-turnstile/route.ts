import { NextRequest, NextResponse } from "next/server";
import { verifyTurnstileToken } from "@/lib/verify-turnstile-server";

const RATE_LIMIT = new Map<string, { count: number; resetAt: number }>();
const MAX_PER_MINUTE = 20;
const WINDOW_MS = 60_000;

function clientIp(request: NextRequest): string {
  return (
    request.headers.get("x-forwarded-for")?.split(",")[0]?.trim() ??
    request.headers.get("x-real-ip") ??
    "unknown"
  );
}

function rateLimitOk(ip: string): boolean {
  const now = Date.now();
  const entry = RATE_LIMIT.get(ip);
  if (!entry || now > entry.resetAt) {
    RATE_LIMIT.set(ip, { count: 1, resetAt: now + WINDOW_MS });
    return true;
  }
  if (entry.count >= MAX_PER_MINUTE) {
    return false;
  }
  entry.count += 1;
  return true;
}

export async function POST(request: NextRequest) {
  const ip = clientIp(request);
  if (!rateLimitOk(ip)) {
    return NextResponse.json({ ok: false, error: "rate_limited" }, { status: 429 });
  }

  let body: { token?: string };
  try {
    body = (await request.json()) as { token?: string };
  } catch {
    return NextResponse.json({ ok: false }, { status: 400 });
  }

  const ok = await verifyTurnstileToken(body.token ?? "", ip);
  return NextResponse.json({ ok }, { status: ok ? 200 : 403 });
}
