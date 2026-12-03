// Hand-written types mirroring the existing Supabase schema used by the
// original admin-5.html / class-23.html. Extend these as you add features
// (exercises, quizzes, competitions, ...).

export interface ClassSession {
  id: string;
  code: string;
  title: string;
  admin_pin_hash: string | null; // legacy — no longer used; ownership now controls teacher access
  created_by: string | null;
  created_at: string;
}

/** A "جلسه" (meeting/lecture) within a class — cells belong to one of these now. */
export interface ClassMeeting {
  id: string;
  class_id: string;
  title: string;
  created_by: string | null;
  created_at: string;
}

export interface PlaygroundCell {
  id: string;
  user_id: string;
  code: string;
  output: string | null;
  tags: string[] | null;
  position: number | null;
  created_at: string;
  updated_at: string | null;
}

/** admin = site owner, manager = head of one institution, teacher / student = classroom roles. */
export type UserRole = "admin" | "manager" | "teacher" | "student";

export interface UserProfile {
  user_id: string;
  display_name: string;
  avatar: string;
  email: string | null;
  role: UserRole;
  /** Set by the database from the role grant; null for students and independent teachers. */
  institution_id?: string | null;
  updated_at: string;
}

/** A teacher explicitly granted co-teacher access to someone else's class. */
export interface ClassTeacher {
  class_id: string;
  user_id: string;
  display_name: string;
  email: string | null;
  added_by: string;
  added_at: string;
}

/** Tracks which authenticated users have visited/joined a class, for the student dashboard. */
export interface ClassMember {
  class_id: string;
  user_id: string;
  display_name: string;
  joined_at: string;
  last_seen_at: string;
}

export interface Team {
  id: string;
  class_id: string;
  name: string;
  color: string;
  created_at: string;
}

export interface TeamMember {
  team_id: string;
  user_id: string;
  display_name: string;
  joined_at: string;
}

export interface Cell {
  id: string;
  class_id: string;
  meeting_id?: string | null;
  team_id: string | null;
  team_name: string | null;
  author_id: string;
  author_name: string;
  /** Merged in client-side from user_profiles; not a real DB column on cells. */
  author_avatar?: string | null;
  code: string;
  output: string | null;
  tags: string[] | null;
  position?: number | null;
  created_at: string;
  updated_at: string | null;
  comments_count?: number;
}

/** In-app notification (named AppNotification to avoid clashing with the browser's Notification). */
export interface AppNotification {
  id: string;
  user_id: string;
  kind: string;
  class_id: string | null;
  class_code: string | null;
  class_title: string | null;
  meeting_id: string | null;
  meeting_title: string | null;
  cell_id: string | null;
  comment_id: string | null;
  cell_author_id: string | null;
  cell_author_name: string | null;
  actor_id: string | null;
  actor_name: string | null;
  preview: string | null;
  read_at: string | null;
  created_at: string;
}

export interface Comment {
  id: string;
  cell_id: string;
  author_id: string;
  author_name: string;
  /** Merged in client-side from user_profiles; not a real DB column on comments. */
  author_avatar?: string | null;
  text: string;
  created_at: string;
}

export type TestKind = "exact" | "checker" | "function";

export interface TestCase {
  input: string;
  expected: string;
  /** "exact" (default): compare the output. "checker": a teacher-written Python check(ctx) judges several runs (random / simulations). */
  kind?: TestKind;
  /** Hidden tests and checkers are stored in the teacher-only exercise_graders table; students never receive them. */
  hidden?: boolean;
  /** Controls `random` for this test, one line each: "seed: 7" · "randint: 4, 2, 6" · "choice: 0, 2" (indexes) · "random: 0.3, 0.9". */
  random?: string;
  /** Checker source: define check(ctx) (and optionally check_all(ctxs)); return False or raise AssertionError("msg") to fail. */
  checker?: string;
  /** Checker tests run this many times with different seeds (1–20). */
  runs?: number;
  // ---- kind "function": the student writes a function, we call it with argument tuples and compare ----
  /** Name of the function the student must define. */
  fn?: string;
  /** "return": compare the returned value · "inplace": compare the first argument after the call. */
  mode?: "return" | "inplace";
  /** "exact" (type-strict) · "unordered" (same elements, any order) · "approx" (numbers within a tolerance). */
  compare?: "exact" | "unordered" | "approx";
  /** return-mode: fail if the function modified its arguments (default true). */
  keep_input?: boolean;
  tol?: number;
  /** One case per line: `args => expected`, both as Python literals, e.g. `[3, 0, 1], 2 => [1, 3, 0]`. */
  cases?: string;
  /** Python: `def generate(rng): return (args…)` — builds random inputs (any length). Needs `solution`. */
  generator?: string;
  /** Python: `def solve(*args)` — the teacher's reference solution used to compute the expected value. */
  solution?: string;
  /** How many generated cases (1–100, default 20). */
  gen_count?: number;
  /**
   * The cases produced from generator + solution, stored as "args => expected" lines so the teacher can see (and edit) them and
   * grading is reproducible. Used instead of re-running generator/solution at grading time.
   */
  generated?: string;
  /** Fingerprint of mode + count + generator + solution at the time `generated` was made (detects a stale list). */
  gen_sig?: string;
}

export interface TestResult {
  input: string;
  expected: string;
  actual: string;
  passed: boolean;
  error?: string | null;
  hidden?: boolean;
  kind?: TestKind;
  /** Why a checker test failed (teacher-written message). */
  message?: string;
  runs?: number;
  runs_passed?: number;
}

export interface Exercise {
  id: string;
  class_id: string;
  title: string;
  description: string | null;
  hint: string | null;
  test_cases: TestCase[];
  /** How many hidden/checker tests exist in exercise_graders (their content is teacher-only). */
  private_tests?: number | null;
  shared_exercise_id?: string | null;
  /** The series ("سری تمرین") this question belongs to; null/undefined = a standalone exercise. */
  set_id?: string | null;
  /** 1 = Basic, 2 = Easy, 3 = Medium, 4 = Hard */
  difficulty?: number | null;
  topic?: string | null;
  /** Students may only submit between opens_at and due_at (either can be empty). */
  opens_at?: string | null;
  due_at?: string | null;
  created_at: string;
  updated_at?: string | null;
}

export type SubmissionStatus = "pending" | "correct" | "partial" | "wrong" | "error";

export interface ExerciseSubmission {
  id?: string;
  exercise_id: string;
  user_id: string;
  author_name: string;
  code: string;
  output: string;
  status: SubmissionStatus;
  score: number;
  passed_tests: number;
  total_tests: number;
  test_results: TestResult[];
  submitted_at: string;
}

export interface SharedExercise {
  id: string;
  title: string;
  description: string | null;
  hint: string | null;
  /** Public tests only. Hidden tests / checkers / function tests live in the teacher-only shared_exercise_graders table. */
  test_cases: TestCase[];
  /** How many private tests that table holds for this exercise (teachers load them when they pick it). */
  private_tests?: number | null;
  created_by_name: string | null;
  use_count: number;
  difficulty?: number | null;
  topic?: string | null;
  created_at: string;
}

export interface QuizQuestion {
  question: string;
  options: string[];
  correct: number;
}

export type QuizStatus = "draft" | "active" | "ended";

export interface Quiz {
  id: string;
  class_id: string;
  title: string;
  time_limit: number; // minutes
  questions: QuizQuestion[];
  status: QuizStatus;
  shared_quiz_id?: string | null;
  started_at?: string | null;
  created_at: string;
}

export interface SharedQuiz {
  id: string;
  title: string;
  time_limit: number;
  questions: QuizQuestion[];
  created_by_name: string | null;
  use_count: number;
  created_at: string;
}

export interface QuizAnswer {
  id?: string;
  quiz_id: string;
  user_id: string;
  author_name: string;
  answers: number[];
  score: number;
  total_questions: number;
  submitted_at: string;
}

export type CompetitionStatus = "draft" | "active" | "ended";

export interface Competition {
  id: string;
  class_id: string;
  title: string;
  description: string | null;
  time_limit: number; // minutes
  status: CompetitionStatus;
  started_at?: string | null;
  created_at: string;
}

export interface CompetitionSubmission {
  id?: string;
  competition_id: string;
  team_id: string;
  team_name: string;
  user_id: string;
  author_name: string;
  code: string;
  submitted_at: string;
  submitter_key: string;
}

// Minimal Database type so `createClient<Database>()` gets some type-safety.
// Not exhaustive — add exercises/quizzes/competitions tables here as you
// bring those features over.
export interface Database {
  public: {
    Tables: {
      class_sessions: { Row: ClassSession; Insert: Partial<ClassSession>; Update: Partial<ClassSession> };
      teams: { Row: Team; Insert: Partial<Team>; Update: Partial<Team> };
      team_members: { Row: TeamMember; Insert: Partial<TeamMember>; Update: Partial<TeamMember> };
      cells: { Row: Cell; Insert: Partial<Cell>; Update: Partial<Cell> };
      comments: { Row: Comment; Insert: Partial<Comment>; Update: Partial<Comment> };
      user_profiles: { Row: UserProfile; Insert: Partial<UserProfile>; Update: Partial<UserProfile> };
      class_teachers: { Row: ClassTeacher; Insert: Partial<ClassTeacher>; Update: Partial<ClassTeacher> };
      class_members: { Row: ClassMember; Insert: Partial<ClassMember>; Update: Partial<ClassMember> };
    };
  };
}

export interface TeamMessage {
  id: string;
  team_id: string;
  class_id: string;
  user_id: string;
  author_name: string;
  avatar: string | null;
  text: string;
  created_at: string;
}

/** Notes ("جزوه") and board ("تخته کلاس") content of a meeting — only teachers can write these. */
export type MaterialKind = "notes" | "board";

export interface MaterialCell {
  id: string;
  class_id: string;
  /** Set for the board (tied to a meeting); null for notes. */
  meeting_id: string | null;
  /** Set for notes (tied to the class); null for the board. */
  note_id: string | null;
  kind: MaterialKind;
  cell_type: "code" | "markdown";
  source: string;
  output: string;
  position: number;
  created_by: string | null;
  created_at: string;
  updated_at: string | null;
}

export interface MaterialFile {
  id: string;
  class_id: string;
  meeting_id: string | null;
  note_id: string | null;
  kind: MaterialKind;
  title: string;
  storage_path: string;
  created_by: string | null;
  created_at: string;
}

/** A titled set of notes ("جزوه") belonging to a class; a class can have many. */
export interface ClassNote {
  id: string;
  class_id: string;
  title: string;
  created_by: string | null;
  created_at: string;
}

/** A named series of exercises (e.g. "سری اول تمرینات"). Its schedule is copied onto every question in it. */
export interface ExerciseSet {
  id: string;
  class_id: string;
  title: string;
  description: string | null;
  opens_at: string | null;
  due_at: string | null;
  created_at: string;
  updated_at?: string | null;
}
