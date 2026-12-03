import { NextRequest, NextResponse } from "next/server";
import { createClient } from "@supabase/supabase-js";
import { adminDb } from "@/lib/adminServer";
import { BACKEND, runOnExecutor } from "@/lib/executor";
import { buildGenerateFiles } from "@/lib/graderHarness";

export const runtime = "nodejs";
export const maxDuration = 60;

/**
 * Teacher tool: runs generate(rng) + solve(*args) on the isolated executor (never inside this Next.js process) and returns the
 * produced cases as "args => expected" lines. The exercise form stores them with the test, so the teacher can read and edit
 * them and grading is reproducible. Only teacher / manager / admin accounts may call it.
 */
const SUPABASE_URL = process.env.NEXT_PUBLIC_SUPABASE_URL as string;
const SUPABASE_ANON = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY as string;
const MAX_SRC = 20_000;
const hits = new Map<string, number[]>();

function rateLimited(userId: string): boolean {
  const now = Date.now();
  const recent = (hits.get(userId) || []).filter((t) => now - t < 60_000);
  recent.push(now);
  hits.set(userId, recent);
  return recent.length > 20;
}

const err = (error: string, status: number) => NextResponse.json({ error }, { status });

export async function POST(req: NextRequest) {
  if (!BACKEND) return err("اجراکننده‌ی کد روی سرور تنظیم نشده؛ از مدیر سایت بخواه CODE_RUNNER رو فعال کنه.", 503);
  const token = req.headers.get("authorization")?.replace(/^Bearer\s+/i, "");
  if (!token) return err("اول وارد حساب کاربریت شو.", 401);
  const { data: auth, error: authError } = await createClient(SUPABASE_URL, SUPABASE_ANON).auth.getUser(token);
  if (authError || !auth.user) return err("نشست شما معتبر نیست؛ دوباره وارد شو.", 401);
  if (rateLimited(auth.user.id)) return err("خیلی سریع درخواست می‌دی؛ چند ثانیه صبر کن.", 429);

  let db;
  try {
    db = adminDb();
  } catch (e) {
    return err(e instanceof Error ? e.message : "تنظیمات سرور ناقصه", 503);
  }
  const { data: profile } = await db.from("user_profiles").select("role").eq("user_id", auth.user.id).maybeSingle();
  if (!profile || !["teacher", "manager", "admin"].includes(profile.role)) return err("این ابزار فقط برای معلم‌هاست.", 403);

  let body: { generator?: unknown; solution?: unknown; mode?: unknown; count?: unknown; seed?: unknown };
  try {
    body = await req.json();
  } catch {
    return err("درخواست نامعتبر", 400);
  }
  const generator = typeof body.generator === "string" ? body.generator : "";
  const solution = typeof body.solution === "string" ? body.solution : "";
  if (!generator.trim() || !solution.trim()) return err("هم generate(rng) و هم solve(*args) لازمه.", 400);
  if (generator.length > MAX_SRC || solution.length > MAX_SRC) return err("کد خیلی بزرگه.", 413);
  const count = Math.max(1, Math.min(100, Number(body.count) || 20));
  const seed = Number.isFinite(Number(body.seed)) ? Math.trunc(Number(body.seed)) : 1;

  try {
    const raw = await runOnExecutor(
      buildGenerateFiles({ generator, solution, mode: body.mode === "inplace" ? "inplace" : "return", gen_count: count, seed }),
      "",
      { grading: true }
    );
    if (raw.signal) return err("تولید حالت‌ها بیش از حد طول کشید؛ generate یا solve سنگینه.", 504);
    let out: { ok: boolean; lines?: string[]; error?: string };
    try {
      out = JSON.parse(raw.stdout);
    } catch {
      console.error("[api/generate-cases] bad output:", raw.stdout.slice(0, 300), raw.stderr.slice(0, 300));
      return err("پاسخ سرور قابل‌خواندن نبود؛ دوباره امتحان کن.", 502);
    }
    if (!out.ok) return err(out.error || "تولید حالت‌ها ناموفق بود.", 422);
    return NextResponse.json({ lines: out.lines || [] });
  } catch (e) {
    console.error("[api/generate-cases] executor failed:", BACKEND, e);
    return err("سرویس اجرا جواب نداد" + (e instanceof Error && e.message ? `: ${e.message.slice(0, 150)}` : ""), 502);
  }
}
