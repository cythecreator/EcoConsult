/**
 * AuditForm.tsx
 * Drop this component into any React + TypeScript project.
 * Dependencies: React 18+, no extra packages required.
 *
 * Set VITE_API_BASE (or REACT_APP_API_BASE) in your .env:
 *   VITE_API_BASE=http://localhost:8000
 */

import React, { useCallback, useRef, useState } from "react";

// ─── Config ──────────────────────────────────────────────────────────────────
const API_BASE =
  (import.meta as any).env?.VITE_API_BASE ??
  process.env.REACT_APP_API_BASE ??
  "http://localhost:8000";

// ─── Field mapping reference ──────────────────────────────────────────────────
// Front-end label          → backend JSON key
// "Postal Code"            → postal_code          (string, required)
// "Building Type"          → building_type        (string, required)
// "Floor Area (m²)"        → floor_area_m2        (number, required)
// "Year Built"             → year_built           (number, required)
// "Heating System"         → heating_system       (string, required)
// "Cooling System"         → cooling_system       (string, required)
// "Lighting Type"          → lighting_type        (string, optional)
// "Renovation Status"      → renovation_status    (string, optional)
// "Window-to-Wall Ratio"   → window_to_wall_ratio (number 0–1, optional)
// "Structural Material"    → structural_material  (string, optional)
// PDF uploads              → pdfs                 (FormData files, optional)

// ─── Types ────────────────────────────────────────────────────────────────────
interface FormValues {
  postal_code: string;
  building_type: string;
  floor_area_m2: string;
  year_built: string;
  heating_system: string;
  cooling_system: string;
  lighting_type: string;
  renovation_status: string;
  window_to_wall_ratio: string;
  structural_material: string;
}

interface FieldErrors {
  [key: string]: string;
}

// ─── Dropdown options (must match backend archetypes.py / main.py) ────────────
const BUILDING_TYPES = [
  "Office", "Hospital", "School", "Retail",
  "Warehouse", "Hotel", "Restaurant", "Residential",
];

const HEATING_SYSTEMS = [
  "Natural Gas Boiler", "Natural Gas Furnace",
  "Electric Baseboard", "Heat Pump",
  "District Heating", "Oil Boiler",
];

const COOLING_SYSTEMS = [
  "Central AC", "Split AC", "Chiller", "No Cooling",
];

const LIGHTING_TYPES = [
  "Mostly LED", "Mostly Fluorescent", "Mostly HID / Metal Halide",
  "Mixed", "Unknown",
];

const STRUCTURAL_MATERIALS = [
  "Concrete", "Steel", "Wood Frame", "Masonry", "Unknown",
];

// ─── Validation ───────────────────────────────────────────────────────────────
function validate(values: FormValues, files: File[]): FieldErrors {
  const errors: FieldErrors = {};

  if (!values.postal_code.trim()) {
    errors.postal_code = "Postal code is required.";
  } else if (values.postal_code.replace(/\s/g, "").length < 3) {
    errors.postal_code = "Enter at least 3 characters.";
  }

  if (!values.building_type) {
    errors.building_type = "Select a building type.";
  }

  const area = parseFloat(values.floor_area_m2);
  if (!values.floor_area_m2) {
    errors.floor_area_m2 = "Floor area is required.";
  } else if (isNaN(area) || area <= 0) {
    errors.floor_area_m2 = "Enter a positive number.";
  } else if (area > 500_000) {
    errors.floor_area_m2 = "Value seems too large — please verify.";
  }

  const year = parseInt(values.year_built, 10);
  if (!values.year_built) {
    errors.year_built = "Year built is required.";
  } else if (isNaN(year) || year < 1850 || year > 2025) {
    errors.year_built = "Enter a year between 1850 and 2025.";
  }

  if (!values.heating_system) {
    errors.heating_system = "Select a heating system.";
  }

  if (!values.cooling_system) {
    errors.cooling_system = "Select a cooling system.";
  }

  if (values.window_to_wall_ratio !== "") {
    const wwr = parseFloat(values.window_to_wall_ratio);
    if (isNaN(wwr) || wwr < 0 || wwr > 1) {
      errors.window_to_wall_ratio = "Enter a value between 0 and 1 (e.g. 0.40).";
    }
  }

  for (const file of files) {
    if (!file.name.toLowerCase().endsWith(".pdf")) {
      errors.pdfs = "Only PDF files are accepted.";
      break;
    }
    if (file.size > 20 * 1024 * 1024) {
      errors.pdfs = `"${file.name}" exceeds the 20 MB limit.`;
      break;
    }
  }

  return errors;
}

// ─── Component ────────────────────────────────────────────────────────────────
export default function AuditForm() {
  const [values, setValues] = useState<FormValues>({
    postal_code: "",
    building_type: "",
    floor_area_m2: "",
    year_built: "",
    heating_system: "",
    cooling_system: "",
    lighting_type: "",
    renovation_status: "",
    window_to_wall_ratio: "",
    structural_material: "",
  });

  const [files, setFiles] = useState<File[]>([]);
  const [errors, setErrors] = useState<FieldErrors>({});
  const [status, setStatus] = useState<"idle" | "loading" | "success" | "error">("idle");
  const [apiError, setApiError] = useState<string>("");
  const fileInputRef = useRef<HTMLInputElement>(null);

  // ── Input handlers ──────────────────────────────────────────────────────────
  const handleChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
      const { name, value } = e.target;
      setValues((prev) => ({ ...prev, [name]: value }));
      setErrors((prev) => ({ ...prev, [name]: "" })); // clear error on change
    },
    []
  );

  const handleFileChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const selected = Array.from(e.target.files ?? []);
      setFiles(selected);
      setErrors((prev) => ({ ...prev, pdfs: "" }));
    },
    []
  );

  // ── Submit ──────────────────────────────────────────────────────────────────
  const handleSubmit = useCallback(
    async (e: React.FormEvent) => {
      e.preventDefault();

      // Front-end validation
      const fieldErrors = validate(values, files);
      if (Object.keys(fieldErrors).length > 0) {
        setErrors(fieldErrors);
        return;
      }

      setStatus("loading");
      setApiError("");

      // Build JSON payload — only include optional fields if filled in
      const payload: Record<string, unknown> = {
        postal_code: values.postal_code.trim().toUpperCase(),
        building_type: values.building_type,
        floor_area_m2: parseFloat(values.floor_area_m2),
        year_built: parseInt(values.year_built, 10),
        heating_system: values.heating_system,
        cooling_system: values.cooling_system,
      };

      if (values.lighting_type)
        payload.lighting_type = values.lighting_type;
      if (values.renovation_status)
        payload.renovation_status = values.renovation_status;
      if (values.window_to_wall_ratio !== "")
        payload.window_to_wall_ratio = parseFloat(values.window_to_wall_ratio);
      if (values.structural_material)
        payload.structural_material = values.structural_material;

      // Build multipart/form-data
      // The backend expects:
      //   data  → JSON string (Form field)
      //   pdfs  → zero or more PDF file uploads
      const formData = new FormData();
      formData.append("data", JSON.stringify(payload));
      for (const file of files) {
        formData.append("pdfs", file, file.name);
      }

      try {
        const response = await fetch(`${API_BASE}/audit/report`, {
          method: "POST",
          body: formData,
          // Do NOT set Content-Type — the browser sets it with the multipart boundary
        });

        if (!response.ok) {
          // Try to parse a structured error from the backend
          let detail = `Server error: ${response.status}`;
          try {
            const json = await response.json();
            if (typeof json.detail === "string") {
              detail = json.detail;
            } else if (json.detail?.message) {
              detail = json.detail.message;
              if (json.detail.missing_fields?.length) {
                detail += `\nMissing: ${json.detail.missing_fields.join(", ")}`;
              }
            }
          } catch {
            // ignore JSON parse failure
          }
          throw new Error(detail);
        }

        // ── Download PDF ────────────────────────────────────────────────────
        const blob = await response.blob();
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        // Prefer filename from Content-Disposition header if present
        const disposition = response.headers.get("Content-Disposition") ?? "";
        const match = disposition.match(/filename="?([^"]+)"?/);
        a.download = match?.[1] ?? `sustainability_audit_${values.postal_code}.pdf`;
        a.href = url;
        document.body.appendChild(a);
        a.click();
        a.remove();
        URL.revokeObjectURL(url);

        setStatus("success");
      } catch (err: unknown) {
        setStatus("error");
        setApiError(err instanceof Error ? err.message : "An unexpected error occurred.");
      }
    },
    [values, files]
  );

  const handleReset = () => {
    setStatus("idle");
    setApiError("");
    setErrors({});
  };

  // ── Render ──────────────────────────────────────────────────────────────────
  return (
    <div style={styles.wrapper}>
      <h1 style={styles.heading}>Building Sustainability Audit</h1>
      <p style={styles.subheading}>
        Fill in the building details below to generate a preliminary energy &amp; carbon report.
      </p>

      <form onSubmit={handleSubmit} noValidate style={styles.form}>

        {/* ── MANDATORY FIELDS ────────────────────────────────────────────── */}
        <fieldset style={styles.fieldset}>
          <legend style={styles.legend}>Required Information</legend>

          <Field label="Postal Code" error={errors.postal_code} required>
            <input
              name="postal_code"
              type="text"
              value={values.postal_code}
              onChange={handleChange}
              placeholder="e.g. H2X 1Y4"
              maxLength={7}
              style={inputStyle(!!errors.postal_code)}
            />
          </Field>

          <Field label="Building Type" error={errors.building_type} required>
            <select
              name="building_type"
              value={values.building_type}
              onChange={handleChange}
              style={inputStyle(!!errors.building_type)}
            >
              <option value="">— Select —</option>
              {BUILDING_TYPES.map((t) => <option key={t}>{t}</option>)}
            </select>
          </Field>

          <Field label="Floor Area (m²)" error={errors.floor_area_m2} required>
            <input
              name="floor_area_m2"
              type="number"
              value={values.floor_area_m2}
              onChange={handleChange}
              placeholder="e.g. 2000"
              min={1}
              step="any"
              style={inputStyle(!!errors.floor_area_m2)}
            />
          </Field>

          <Field label="Year Built" error={errors.year_built} required>
            <input
              name="year_built"
              type="number"
              value={values.year_built}
              onChange={handleChange}
              placeholder="e.g. 1995"
              min={1850}
              max={2025}
              style={inputStyle(!!errors.year_built)}
            />
          </Field>

          <Field label="Heating System" error={errors.heating_system} required>
            <select
              name="heating_system"
              value={values.heating_system}
              onChange={handleChange}
              style={inputStyle(!!errors.heating_system)}
            >
              <option value="">— Select —</option>
              {HEATING_SYSTEMS.map((s) => <option key={s}>{s}</option>)}
            </select>
          </Field>

          <Field label="Cooling System" error={errors.cooling_system} required>
            <select
              name="cooling_system"
              value={values.cooling_system}
              onChange={handleChange}
              style={inputStyle(!!errors.cooling_system)}
            >
              <option value="">— Select —</option>
              {COOLING_SYSTEMS.map((s) => <option key={s}>{s}</option>)}
            </select>
          </Field>
        </fieldset>

        {/* ── OPTIONAL FIELDS ─────────────────────────────────────────────── */}
        <fieldset style={styles.fieldset}>
          <legend style={styles.legend}>Optional Details</legend>

          <Field label="Lighting Type" error={errors.lighting_type}>
            <select
              name="lighting_type"
              value={values.lighting_type}
              onChange={handleChange}
              style={inputStyle(false)}
            >
              <option value="">— Select (recommended) —</option>
              {LIGHTING_TYPES.map((t) => <option key={t}>{t}</option>)}
            </select>
          </Field>

          <Field label="Renovation Status" error={errors.renovation_status}>
            <select
              name="renovation_status"
              value={values.renovation_status}
              onChange={handleChange}
              style={inputStyle(false)}
            >
              <option value="">— Select —</option>
              <option value="Yes">Yes — building has been renovated</option>
              <option value="No">No — no significant renovations</option>
            </select>
          </Field>

          <Field
            label="Window-to-Wall Ratio"
            hint="Decimal between 0 and 1 (e.g. 0.40 = 40%)"
            error={errors.window_to_wall_ratio}
          >
            <input
              name="window_to_wall_ratio"
              type="number"
              value={values.window_to_wall_ratio}
              onChange={handleChange}
              placeholder="e.g. 0.40"
              min={0}
              max={1}
              step={0.01}
              style={inputStyle(!!errors.window_to_wall_ratio)}
            />
          </Field>

          <Field label="Structural Material" error={errors.structural_material}>
            <select
              name="structural_material"
              value={values.structural_material}
              onChange={handleChange}
              style={inputStyle(false)}
            >
              <option value="">— Select —</option>
              {STRUCTURAL_MATERIALS.map((m) => <option key={m}>{m}</option>)}
            </select>
          </Field>
        </fieldset>

        {/* ── PDF UPLOADS ─────────────────────────────────────────────────── */}
        <fieldset style={styles.fieldset}>
          <legend style={styles.legend}>Document Uploads (optional)</legend>
          <p style={styles.hint}>
            Upload floor plans or MEP diagrams (PDF only, max 20 MB each).
            These will be appended as an annex in the report.
          </p>

          <div style={styles.uploadArea} onClick={() => fileInputRef.current?.click()}>
            <input
              ref={fileInputRef}
              type="file"
              accept=".pdf,application/pdf"
              multiple
              onChange={handleFileChange}
              style={{ display: "none" }}
            />
            <span style={styles.uploadIcon}>📄</span>
            <span style={styles.uploadText}>
              {files.length === 0
                ? "Click to select PDF files"
                : files.map((f) => f.name).join(", ")}
            </span>
          </div>
          {errors.pdfs && <p style={styles.errorText}>{errors.pdfs}</p>}
          {files.length > 0 && (
            <button
              type="button"
              onClick={() => { setFiles([]); if (fileInputRef.current) fileInputRef.current.value = ""; }}
              style={styles.clearBtn}
            >
              Clear files
            </button>
          )}
        </fieldset>

        {/* ── STATUS ──────────────────────────────────────────────────────── */}
        {status === "error" && (
          <div style={styles.errorBanner}>
            <strong>Request failed:</strong> {apiError}
            <button type="button" onClick={handleReset} style={styles.retryBtn}>
              Try again
            </button>
          </div>
        )}

        {status === "success" && (
          <div style={styles.successBanner}>
            Report generated successfully — check your downloads.
            <button type="button" onClick={handleReset} style={styles.retryBtn}>
              New audit
            </button>
          </div>
        )}

        {/* ── SUBMIT ──────────────────────────────────────────────────────── */}
        {(status === "idle" || status === "loading") && (
          <button
            type="submit"
            disabled={status === "loading"}
            style={{
              ...styles.submitBtn,
              opacity: status === "loading" ? 0.7 : 1,
              cursor: status === "loading" ? "not-allowed" : "pointer",
            }}
          >
            {status === "loading" ? "Generating report…" : "Generate PDF Report"}
          </button>
        )}
      </form>
    </div>
  );
}

// ─── Field wrapper component ──────────────────────────────────────────────────
function Field({
  label,
  hint,
  error,
  required,
  children,
}: {
  label: string;
  hint?: string;
  error?: string;
  required?: boolean;
  children: React.ReactNode;
}) {
  return (
    <div style={styles.fieldRow}>
      <label style={styles.label}>
        {label}
        {required && <span style={styles.required}> *</span>}
      </label>
      {hint && <p style={styles.hint}>{hint}</p>}
      {children}
      {error && <p style={styles.errorText}>{error}</p>}
    </div>
  );
}

// ─── Styles ───────────────────────────────────────────────────────────────────
const inputStyle = (hasError: boolean): React.CSSProperties => ({
  width: "100%",
  padding: "10px 12px",
  fontSize: "14px",
  borderRadius: "6px",
  border: `1.5px solid ${hasError ? "#C62828" : "#B0BEC5"}`,
  outline: "none",
  boxSizing: "border-box",
  backgroundColor: "#FAFAFA",
  color: "#263238",
  transition: "border-color 0.2s",
});

const styles: Record<string, React.CSSProperties> = {
  wrapper: {
    maxWidth: 640,
    margin: "40px auto",
    padding: "32px",
    fontFamily: "'Inter', 'Segoe UI', sans-serif",
    color: "#263238",
    backgroundColor: "#FFFFFF",
    borderRadius: "12px",
    boxShadow: "0 4px 24px rgba(0,0,0,0.10)",
  },
  heading: {
    fontSize: "22px",
    fontWeight: 700,
    margin: "0 0 6px",
    color: "#1B5E20",
  },
  subheading: {
    fontSize: "14px",
    color: "#546E7A",
    margin: "0 0 24px",
  },
  form: {
    display: "flex",
    flexDirection: "column",
    gap: "20px",
  },
  fieldset: {
    border: "1px solid #E0E0E0",
    borderRadius: "8px",
    padding: "16px 20px",
    display: "flex",
    flexDirection: "column",
    gap: "14px",
  },
  legend: {
    fontSize: "13px",
    fontWeight: 600,
    color: "#1B5E20",
    padding: "0 6px",
    textTransform: "uppercase",
    letterSpacing: "0.05em",
  },
  fieldRow: {
    display: "flex",
    flexDirection: "column",
    gap: "4px",
  },
  label: {
    fontSize: "13.5px",
    fontWeight: 600,
    color: "#37474F",
  },
  hint: {
    fontSize: "12px",
    color: "#78909C",
    margin: "0",
  },
  required: {
    color: "#C62828",
  },
  errorText: {
    fontSize: "12px",
    color: "#C62828",
    margin: "2px 0 0",
  },
  uploadArea: {
    border: "2px dashed #90A4AE",
    borderRadius: "8px",
    padding: "20px",
    textAlign: "center",
    cursor: "pointer",
    backgroundColor: "#F5F5F5",
    display: "flex",
    flexDirection: "column",
    alignItems: "center",
    gap: "8px",
  },
  uploadIcon: {
    fontSize: "28px",
  },
  uploadText: {
    fontSize: "13px",
    color: "#546E7A",
    wordBreak: "break-all",
  },
  clearBtn: {
    alignSelf: "flex-start",
    background: "none",
    border: "none",
    color: "#C62828",
    fontSize: "12px",
    cursor: "pointer",
    padding: "2px 0",
  },
  submitBtn: {
    padding: "14px",
    fontSize: "15px",
    fontWeight: 700,
    background: "#1B5E20",
    color: "#FFFFFF",
    border: "none",
    borderRadius: "8px",
    letterSpacing: "0.03em",
    transition: "background 0.2s",
  },
  errorBanner: {
    padding: "14px 16px",
    backgroundColor: "#FFEBEE",
    border: "1px solid #EF9A9A",
    borderRadius: "8px",
    fontSize: "13px",
    color: "#C62828",
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    gap: "12px",
    whiteSpace: "pre-wrap",
  },
  successBanner: {
    padding: "14px 16px",
    backgroundColor: "#E8F5E9",
    border: "1px solid #A5D6A7",
    borderRadius: "8px",
    fontSize: "13px",
    color: "#1B5E20",
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    gap: "12px",
  },
  retryBtn: {
    background: "none",
    border: "1px solid currentColor",
    borderRadius: "6px",
    padding: "4px 10px",
    fontSize: "12px",
    cursor: "pointer",
    color: "inherit",
    whiteSpace: "nowrap",
    flexShrink: 0,
  },
};
