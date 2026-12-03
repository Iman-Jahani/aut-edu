import { supabase } from "@/lib/supabase";
import { GradeError } from "@/lib/grade";

/** Asks the server to run generate(rng) + solve(*args) and returns the cases as "args => expected" lines. */
export async function generateCases(p: { generator: string; solution: string; mode?: "return" | "inplace"; count?: number; seed?: number }): Promise<string[]> {
  const { data } = await supabase.auth.getSession();
  const token = data.session?.access_token;
  if (!token) throw new GradeError("اول وارد حساب کاربریت شو.", 401);
  let res: Response;
  try {
    res = await fetch("/api/generate-cases", {
      method: "POST",
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
      body: JSON.stringify(p),
    });
  } catch {
    throw new GradeError("به سرور وصل نشدم؛ اینترنتت رو چک کن و دوباره امتحان کن.", 0);
  }
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new GradeError(body.error || "تولید حالت‌ها ناموفق بود", res.status);
  return (body.lines as string[]) || [];
}
