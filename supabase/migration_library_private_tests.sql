-- ===== کتابخونه‌ی تمرین‌ها: تست‌های مخفی / چک‌کننده / تابعی هم همراه تمرین ذخیره بشن =====
-- کتابخونه برای همه (حتی بدون ورود) خوندنیه، پس بخش محرمانه‌ی تمرین (راه‌حل معلم داخل تست تابعی، چک‌کننده‌ها و
-- تست‌های مخفی) توی یه جدول جدا می‌ره که فقط حساب‌های معلم/مدیر/ادمین می‌تونن بخونن. دانشجوها هیچ‌وقت نمی‌بینن.
-- بخش عمومی (تست‌های دیده‌شدنی) مثل قبل توی shared_exercises.test_cases می‌مونه.
-- وقتی معلمی تمرین رو از کتابخونه برمی‌داره، بخش محرمانه هم کپی می‌شه توی exercise_graders خودِ کلاسش.
-- امنه چندبار اجرا بشه. نیاز به migration_grading.sql قبلش نیست، ولی بدون اون تست‌های مخفی کار نمی‌کنن.

create or replace function is_teacher_account() returns boolean
language sql stable security definer set search_path = public as $$
  select exists (select 1 from user_profiles where user_id = auth.uid() and role in ('teacher', 'manager', 'admin'));
$$;

alter table shared_exercises add column if not exists private_tests int not null default 0;

create table if not exists shared_exercise_graders (
  shared_id uuid primary key references shared_exercises(id) on delete cascade,
  tests jsonb not null default '[]'::jsonb,
  created_by uuid,
  created_at timestamptz not null default now()
);

alter table shared_exercise_graders enable row level security;
do $$
declare r record;
begin
  for r in select policyname from pg_policies where schemaname = 'public' and tablename = 'shared_exercise_graders' loop
    execute format('drop policy %I on shared_exercise_graders', r.policyname);
  end loop;
end $$;
-- خواندن: فقط حساب‌های معلم/مدیر/ادمین (دانشجو نه)
create policy shared_exercise_graders_select on shared_exercise_graders for select to authenticated using (is_teacher_account());
-- اضافه کردن: فقط معلمی که خودش تمرین رو به کتابخونه اضافه می‌کنه
create policy shared_exercise_graders_insert on shared_exercise_graders for insert to authenticated
  with check (created_by = auth.uid() and exists (select 1 from user_profiles where user_id = auth.uid() and role = 'teacher'));
-- (ویرایش/حذف فقط از طریق API ادمین با service role؛ با حذف تمرین کتابخونه، این ردیف هم خودکار پاک می‌شه)
