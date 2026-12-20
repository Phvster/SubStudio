-- Lược đồ CSDL của một dự án SubStudio (mỗi dự án một tệp project.db).
-- Phiên bản lược đồ lưu ở PRAGMA user_version (đặt trong mã, không đặt ở đây).
-- Mốc thời gian trong video: INTEGER mili-giây. Thời điểm theo đồng hồ: INTEGER epoch mili-giây.

CREATE TABLE project (
    id                  INTEGER PRIMARY KEY,
    name                TEXT    NOT NULL,
    created_at          INTEGER NOT NULL,
    updated_at          INTEGER NOT NULL,
    schema_version      INTEGER NOT NULL,
    -- SegmentationRules
    max_chars_per_line  INTEGER NOT NULL CHECK (max_chars_per_line > 0),
    max_lines           INTEGER NOT NULL CHECK (max_lines > 0),
    min_duration_ms     INTEGER NOT NULL CHECK (min_duration_ms >= 0),
    max_duration_ms     INTEGER NOT NULL CHECK (max_duration_ms > min_duration_ms),
    max_cps             REAL    NOT NULL CHECK (max_cps > 0),
    min_gap_ms          INTEGER NOT NULL CHECK (min_gap_ms >= 0),
    pause_ms            INTEGER NOT NULL CHECK (pause_ms >= 0)
);

-- Mỗi dự án gắn cố định MỘT video (quyết định 6).
CREATE TABLE media_file (
    id           INTEGER PRIMARY KEY,
    project_id   INTEGER NOT NULL UNIQUE REFERENCES project (id) ON DELETE CASCADE,
    path         TEXT    NOT NULL,
    file_size    INTEGER NOT NULL CHECK (file_size >= 0),
    mtime        INTEGER NOT NULL,
    duration_ms  INTEGER NOT NULL CHECK (duration_ms > 0),
    width        INTEGER,
    height       INTEGER,
    fps          REAL,
    video_codec  TEXT,
    audio_codec  TEXT,
    has_audio    INTEGER NOT NULL CHECK (has_audio IN (0, 1))
);

CREATE TABLE transcription_run (
    id           INTEGER PRIMARY KEY,
    project_id   INTEGER NOT NULL REFERENCES project (id) ON DELETE CASCADE,
    engine       TEXT    NOT NULL,
    model_name   TEXT    NOT NULL,
    language     TEXT,
    params_json  TEXT    NOT NULL DEFAULT '{}',
    status       TEXT    NOT NULL CHECK (status IN ('running', 'done', 'cancelled', 'failed')),
    started_at   INTEGER NOT NULL,
    finished_at  INTEGER,
    elapsed_ms   INTEGER CHECK (elapsed_ms IS NULL OR elapsed_ms >= 0)
);

-- Kết quả gốc của AI: chỉ thêm, không bao giờ sửa (quy ước 3).
CREATE TABLE segment (
    id                 INTEGER PRIMARY KEY,
    run_id             INTEGER NOT NULL REFERENCES transcription_run (id) ON DELETE CASCADE,
    idx                INTEGER NOT NULL,
    start_ms           INTEGER NOT NULL CHECK (start_ms >= 0),
    end_ms             INTEGER NOT NULL CHECK (end_ms >= start_ms),
    text               TEXT    NOT NULL,
    avg_logprob        REAL    NOT NULL,
    no_speech_prob     REAL    NOT NULL,
    compression_ratio  REAL    NOT NULL,
    UNIQUE (run_id, idx)
);

CREATE TABLE word (
    id           INTEGER PRIMARY KEY,
    segment_id   INTEGER NOT NULL REFERENCES segment (id) ON DELETE CASCADE,
    idx          INTEGER NOT NULL,
    start_ms     INTEGER NOT NULL CHECK (start_ms >= 0),
    end_ms       INTEGER NOT NULL CHECK (end_ms >= start_ms),  -- Whisper có từ dài 0 ms
    text         TEXT    NOT NULL,
    probability  REAL    NOT NULL,
    UNIQUE (segment_id, idx)
);

-- Phụ đề: đối tượng duy nhất người dùng được sửa.
CREATE TABLE cue (
    id            INTEGER PRIMARY KEY,
    project_id    INTEGER NOT NULL REFERENCES project (id) ON DELETE CASCADE,
    run_id        INTEGER REFERENCES transcription_run (id) ON DELETE SET NULL,
    segment_id    INTEGER REFERENCES segment (id) ON DELETE SET NULL,  -- segment chứa từ đầu tiên (quyết định 5)
    start_ms      INTEGER NOT NULL CHECK (start_ms >= 0),
    end_ms        INTEGER NOT NULL,
    text          TEXT    NOT NULL,
    source        TEXT    NOT NULL CHECK (source IN ('ai', 'manual', 'imported')),
    needs_review  INTEGER NOT NULL DEFAULT 0 CHECK (needs_review IN (0, 1)),
    edited_at     INTEGER,  -- v3: epoch ms lần người dùng sửa gần nhất, NULL = chưa sửa
    CHECK (end_ms > start_ms)
);

CREATE INDEX idx_segment_run ON segment (run_id, idx);
CREATE INDEX idx_word_segment ON word (segment_id, idx);
CREATE INDEX idx_cue_project_start ON cue (project_id, start_ms);
CREATE INDEX idx_run_project ON transcription_run (project_id, started_at);

-- Từ điển dự án (lược đồ v2, Vòng 2 A3): tên riêng/thuật ngữ gợi ý cho bộ nhận dạng, theo thứ tự người dùng nhập.
-- Giữ ĐỒNG BỘ với migration v1→v2 trong migrations.py (test so sánh lược đồ mới tạo và lược đồ sau migration).
CREATE TABLE vocabulary_term (
    id          INTEGER PRIMARY KEY,
    project_id  INTEGER NOT NULL REFERENCES project (id) ON DELETE CASCADE,
    position    INTEGER NOT NULL CHECK (position >= 0),
    term        TEXT    NOT NULL CHECK (length(term) > 0),
    UNIQUE (project_id, position)
);

-- Nhật ký thao tác biên tập (lược đồ v3): mỗi lần làm/hoàn tác/làm lại một dòng → đo thời gian & số thao tác sửa.
CREATE TABLE edit_log (
    id          INTEGER PRIMARY KEY,
    project_id  INTEGER NOT NULL REFERENCES project (id) ON DELETE CASCADE,
    at_ms       INTEGER NOT NULL,
    action      TEXT    NOT NULL CHECK (action IN ('do', 'undo', 'redo')),
    command     TEXT    NOT NULL,
    cue_count   INTEGER NOT NULL CHECK (cue_count >= 0)
);
