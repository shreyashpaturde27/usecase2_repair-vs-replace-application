const DEFAULT_TEMPLATE = {
  case_id: "CASE-NEW-001",
  product_category: "washing_machine",
  product_age_months: 36,
  purchase_price: 35000,
  replacement_price: 40000,
  warranty_status: "out_of_warranty",
  fault_category: "noise_or_vibration",
  parts: [
    {
      sku: "WM-PART-001",
      description: "Example replacement part",
      price: 2500,
      lead_time_days: 5
    }
  ],
  labour_hours: 2,
  labour_rate_per_hour: 900,
  technician_travel_minutes: 30,
  prior_repairs_12m: 0,
  customer_sentiment: "neutral",
  symptom_text: "Describe the product condition here. Example: The washing machine makes a loud noise during the spin cycle."
};

const PRESETS = {
  c2001: {
    case_id: "C-2001",
    product_category: "washing_machine",
    product_age_months: 30,
    purchase_price: 38000,
    replacement_price: 36000,
    warranty_status: "out_of_warranty",
    fault_category: "motor_or_drive",
    parts: [
      {
        sku: "WM-MTR-114",
        description: "Drive motor",
        price: 6200,
        lead_time_days: 4
      }
    ],
    labour_hours: 1.5,
    labour_rate_per_hour: 900,
    technician_travel_minutes: 40,
    prior_repairs_12m: 0,
    customer_sentiment: "neutral",
    symptom_text: "drum does not turn, motor hums"
  },
  c2002: {
    case_id: "C-2002",
    product_category: "refrigerator",
    product_age_months: 8,
    purchase_price: 52000,
    replacement_price: 49000,
    warranty_status: "in_warranty",
    fault_category: "not_cooling",
    parts: [
      {
        sku: "RF-CMP-220",
        description: "Compressor",
        price: 14500,
        lead_time_days: 28
      }
    ],
    labour_hours: 2.0,
    labour_rate_per_hour: 900,
    technician_travel_minutes: 25,
    prior_repairs_12m: 0,
    customer_sentiment: "negative",
    symptom_text: "fridge warm for 3 days, food spoiled"
  },
  c2003: {
    case_id: "C-2003",
    product_category: "dishwasher",
    product_age_months: 50,
    purchase_price: 41000,
    replacement_price: null,
    warranty_status: "extended",
    fault_category: "water_leak",
    parts: [
      {
        sku: "DW-PMP-031",
        description: "Drain pump",
        price: null,
        lead_time_days: 6
      }
    ],
    labour_hours: 1.0,
    labour_rate_per_hour: 900,
    technician_travel_minutes: 70,
    prior_repairs_12m: 2,
    customer_sentiment: "negative",
    symptom_text: "third leak this year, I want this sorted or taken away"
  },
  hazard: {
    case_id: "C-HAZARD",
    product_category: "microwave",
    product_age_months: 12,
    purchase_price: 15000,
    replacement_price: 15000,
    warranty_status: "in_warranty",
    fault_category: "electrical_or_control_board",
    parts: [],
    labour_hours: 1.0,
    labour_rate_per_hour: 800,
    technician_travel_minutes: 30,
    prior_repairs_12m: 0,
    customer_sentiment: "negative",
    symptom_text: "sparks and smoke coming from the power vent"
  }
};

const jsonEditor = document.getElementById("jsonEditor");
const btnSubmit = document.getElementById("btnSubmit");
const btnFormat = document.getElementById("btnFormat");
const resultEmpty = document.getElementById("resultEmpty");
const resultContent = document.getElementById("resultContent");
const decisionBanner = document.getElementById("decisionBanner");
const decisionTitle = document.getElementById("decisionTitle");
const decisionCost = document.getElementById("decisionCost");
const metricCaseId = document.getElementById("metricCaseId");
const metricConfidence = document.getElementById("metricConfidence");
const confidenceBar = document.getElementById("confidenceBar");
const reasonText = document.getElementById("reasonText");
const rawResponse = document.getElementById("rawResponse");
const responseStatusBadge = document.getElementById("responseStatusBadge");
const healthBadge = document.getElementById("healthBadge");
const healthStatus = document.getElementById("healthStatus");

// Tab and upload elements
const tabJson = document.getElementById("tabJson");
const tabUpload = document.getElementById("tabUpload");
const jsonModeContainer = document.getElementById("jsonModeContainer");
const uploadModeContainer = document.getElementById("uploadModeContainer");
const dropzone = document.getElementById("dropzone");
const fileInput = document.getElementById("fileInput");
const btnUploadSubmit = document.getElementById("btnUploadSubmit");

let selectedFile = null;

// Initialize with the standard predefined template
jsonEditor.value = JSON.stringify(DEFAULT_TEMPLATE, null, 2);

// Preset loaders
const btnLoadDefault = document.getElementById("loadDefault");
if (btnLoadDefault) {
  btnLoadDefault.addEventListener("click", () => {
    jsonEditor.value = JSON.stringify(DEFAULT_TEMPLATE, null, 2);
  });
}

document.getElementById("loadC2001").addEventListener("click", () => {
  jsonEditor.value = JSON.stringify(PRESETS.c2001, null, 2);
  evaluateCase();
});

document.getElementById("loadC2002").addEventListener("click", () => {
  jsonEditor.value = JSON.stringify(PRESETS.c2002, null, 2);
  evaluateCase();
});

document.getElementById("loadC2003").addEventListener("click", () => {
  jsonEditor.value = JSON.stringify(PRESETS.c2003, null, 2);
  evaluateCase();
});

document.getElementById("loadHazard").addEventListener("click", () => {
  jsonEditor.value = JSON.stringify(PRESETS.hazard, null, 2);
  evaluateCase();
});

// Format JSON
btnFormat.addEventListener("click", () => {
  try {
    const parsed = JSON.parse(jsonEditor.value);
    jsonEditor.value = JSON.stringify(parsed, null, 2);
  } catch (err) {
    alert("Invalid JSON: " + err.message);
  }
});

// Health check ping
async function checkHealth() {
  try {
    const res = await fetch("/health");
    if (res.ok) {
      const data = await res.json();
      if (data.status === "ok") {
        healthBadge.className = "health-badge ok";
        healthStatus.textContent = "Service Healthy (/health 200 OK)";
        return;
      }
    }
    throw new Error("Unhealthy response");
  } catch (e) {
    healthBadge.className = "health-badge error";
    healthStatus.textContent = "Service Offline";
  }
}

// Evaluate Case via POST /decide
async function evaluateCase() {
  let payload;
  try {
    payload = JSON.parse(jsonEditor.value);
  } catch (err) {
    alert("Please fix JSON syntax before submitting: " + err.message);
    return;
  }

  responseStatusBadge.textContent = "Evaluating...";

  try {
    const startTime = performance.now();
    const res = await fetch("/decide", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });

    const elapsed = Math.round(performance.now() - startTime);

    if (!res.ok) {
      const errData = await res.json().catch(() => ({}));
      throw new Error(errData.detail || `HTTP ${res.status}`);
    }

    const data = await res.json();
    renderResult(data, elapsed);
  } catch (err) {
    responseStatusBadge.textContent = "Error";
    alert("API Request Failed: " + err.message);
  }
}

btnSubmit.addEventListener("click", evaluateCase);

// Render decision outcome
function renderResult(data, elapsedMs) {
  resultEmpty.classList.add("hidden");
  resultContent.classList.remove("hidden");

  responseStatusBadge.textContent = `Completed in ${elapsedMs}ms`;

  const dec = data.decision.toLowerCase();
  decisionBanner.className = `decision-banner ${dec}`;
  decisionTitle.textContent = data.decision.toUpperCase();

  if (data.estimated_repair_cost !== null && data.estimated_repair_cost !== undefined) {
    decisionCost.textContent = `${Number(data.estimated_repair_cost).toLocaleString(undefined, {
      minimumFractionDigits: 1,
      maximumFractionDigits: 2
    })}`;
  } else {
    decisionCost.textContent = "null (uncomputable)";
  }

  metricCaseId.textContent = data.case_id;

  const confPercent = Math.round(data.confidence * 100);
  metricConfidence.textContent = `${confPercent}% (${data.confidence})`;
  confidenceBar.style.width = `${confPercent}%`;

  reasonText.textContent = data.reason;
  rawResponse.textContent = JSON.stringify(data, null, 2);
}

// Tab navigation
tabJson.addEventListener("click", () => {
  tabJson.classList.add("active");
  tabUpload.classList.remove("active");
  jsonModeContainer.classList.remove("hidden");
  uploadModeContainer.classList.add("hidden");
});

tabUpload.addEventListener("click", () => {
  tabUpload.classList.add("active");
  tabJson.classList.remove("active");
  uploadModeContainer.classList.remove("hidden");
  jsonModeContainer.classList.add("hidden");
});

// File upload
dropzone.addEventListener("click", () => fileInput.click());

dropzone.addEventListener("dragover", (e) => {
  e.preventDefault();
  dropzone.style.borderColor = "#3b82f6";
});

dropzone.addEventListener("dragleave", () => {
  dropzone.style.borderColor = "";
});

dropzone.addEventListener("drop", (e) => {
  e.preventDefault();
  dropzone.style.borderColor = "";
  if (e.dataTransfer.files.length > 0) {
    handleFile(e.dataTransfer.files[0]);
  }
});

fileInput.addEventListener("change", () => {
  if (fileInput.files.length > 0) {
    handleFile(fileInput.files[0]);
  }
});

function handleFile(file) {
  selectedFile = file;
  dropzone.querySelector("p").innerHTML = `Selected: <strong>${file.name}</strong> (${Math.round(file.size / 1024)} KB)`;
  btnUploadSubmit.disabled = false;
}

btnUploadSubmit.addEventListener("click", async () => {
  if (!selectedFile) return;

  const formData = new FormData();
  formData.append("file", selectedFile);

  responseStatusBadge.textContent = "Processing file...";

  try {
    const res = await fetch("/decide/upload", {
      method: "POST",
      body: formData
    });

    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `HTTP ${res.status}`);
    }

    const data = await res.json();
    if (Array.isArray(data)) {
      renderResult(data[0], 0);
      rawResponse.textContent = JSON.stringify(data, null, 2);
      responseStatusBadge.textContent = `Batch processed ${data.length} cases`;
    } else {
      renderResult(data, 0);
    }
  } catch (err) {
    alert("Upload failed: " + err.message);
  }
});

// Poll health check once on load
checkHealth();
