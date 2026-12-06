
import { useState } from "react";
import type { ChangeEvent } from "react";

import {
  FileUp,
  FileText,
  X,
  CheckCircle,
  AlertCircle,
  LoaderCircle,
  Database,
  BrainCircuit,
  RefreshCw,
} from "lucide-react";

import api from "../lib/api";


// --------------------------------------------------
// TYPES
// --------------------------------------------------

interface UploadResponse {
  success: boolean;
  message: string;
  file_id: string;
  original_filename: string;
  content_type: string;
  size_bytes: number;
  bucket: string;
  storage_key: string;
}

interface ExtractionLineItem {
  description: string;
  quantity?: number | null;
  unit_price?: number | null;
  amount?: number | null;
}

interface ExtractionData {
  vendor_name?: string | null;
  invoice_number?: string | null;
  invoice_date?: string | null;
  currency?: string | null;

  subtotal?: number | null;
  tax_amount?: number | null;
  total_amount?: number | null;

  line_items?: ExtractionLineItem[];

  confidence?: Record<string, number>;
}

interface ExtractionResponse {
  success: boolean;
  message: string;
  invoice_id: number;
  vendor_name?: string | null;
  vendor_approved?: boolean | null;
  invoice_status?: string;
  extracted_text?: string;
  extracted_data: ExtractionData;
  database_status: string;
}

type ProcessingStage =
  | "idle"
  | "uploading"
  | "extracting"
  | "completed";


// --------------------------------------------------
// CONSTANTS
// --------------------------------------------------

const MAX_FILE_SIZE = 10 * 1024 * 1024;

const ALLOWED_TYPES = [
  "application/pdf",
  "image/png",
  "image/jpeg",
];


// --------------------------------------------------
// HELPER FUNCTIONS
// --------------------------------------------------

function getErrorMessage(
  error: unknown,
  fallback: string
): string {
  if (
    typeof error === "object" &&
    error !== null &&
    "response" in error
  ) {
    const axiosError = error as {
      response?: {
        data?: {
          detail?: unknown;
          message?: unknown;
        };
      };
    };

    const detail = axiosError.response?.data?.detail;

    if (typeof detail === "string") {
      return detail;
    }

    if (
      typeof detail === "object" &&
      detail !== null &&
      "message" in detail
    ) {
      return String(
        (detail as { message: unknown }).message
      );
    }

    const message = axiosError.response?.data?.message;

    if (typeof message === "string") {
      return message;
    }

    return fallback;
  }

  if (
    typeof error === "object" &&
    error !== null &&
    "message" in error
  ) {
    return String(
      (error as { message: unknown }).message
    );
  }

  return fallback;
}



function formatAmount(
  value?: number | null,
  currency = "INR"
): string {

  if (value === null || value === undefined) {
    return "Not available";
  }

  try {

    return new Intl.NumberFormat("en-IN", {
      style: "currency",
      currency,
      maximumFractionDigits: 2,
    }).format(value);

  } catch {

    return `${currency} ${value.toFixed(2)}`;
  }
}


// --------------------------------------------------
// UPLOAD INVOICE COMPONENT
// --------------------------------------------------

export default function UploadInvoice() {

  const [selectedFile, setSelectedFile] =
    useState<File | null>(null);

  const [stage, setStage] =
    useState<ProcessingStage>("idle");

  const [progress, setProgress] =
    useState(0);

  const [message, setMessage] =
    useState("");

  const [error, setError] =
    useState("");

  const [uploadResult, setUploadResult] =
    useState<UploadResponse | null>(null);

  const [extractionResult, setExtractionResult] =
    useState<ExtractionResponse | null>(null);


  const processing =
    stage === "uploading" ||
    stage === "extracting";


  // ------------------------------------------------
  // FILE SELECTION
  // ------------------------------------------------

  function handleFileChange(
    event: ChangeEvent<HTMLInputElement>
  ) {

    const file = event.target.files?.[0];

    setMessage("");
    setError("");
    setUploadResult(null);
    setExtractionResult(null);
    setProgress(0);
    setStage("idle");

    if (!file) {
      return;
    }

    if (!ALLOWED_TYPES.includes(file.type)) {

      setSelectedFile(null);

      setError(
        "Only PDF, PNG and JPG files are allowed."
      );

      event.target.value = "";

      return;
    }

    if (file.size === 0) {

      setSelectedFile(null);

      setError(
        "The selected file is empty."
      );

      event.target.value = "";

      return;
    }

    if (file.size > MAX_FILE_SIZE) {

      setSelectedFile(null);

      setError(
        "File size must not exceed 10 MB."
      );

      event.target.value = "";

      return;
    }

    setSelectedFile(file);
  }


  // ------------------------------------------------
  // REMOVE SELECTED FILE
  // ------------------------------------------------

  function removeFile() {

    if (processing) {
      return;
    }

    setSelectedFile(null);
    setProgress(0);
    setError("");
    setMessage("");
    setUploadResult(null);
    setExtractionResult(null);
    setStage("idle");
  }


  // ------------------------------------------------
  // UPLOAD AND AI EXTRACTION
  // ------------------------------------------------

  async function handleUpload() {

    if (!selectedFile) {

      setError(
        "Please select an invoice first."
      );

      return;
    }

    setStage("uploading");
    setProgress(0);

    setError("");
    setMessage("");

    setUploadResult(null);
    setExtractionResult(null);

    let uploadSucceeded = false;

    // Create multipart form data.
    const formData = new FormData();

    formData.append(
      "file",
      selectedFile
    );


    try {

      // --------------------------------------------
      // STEP 1: UPLOAD FILE TO MINIO
      // --------------------------------------------

      const uploadResponse =
        await api.post<UploadResponse>(
          "/api/v1/uploads/",
          formData,
          {
            onUploadProgress: (event) => {

              if (event.total) {

                const percentage = Math.round(
                  (event.loaded * 100) / event.total
                );

                setProgress(percentage);
              }
            },
          }
        );


      const uploaded = uploadResponse.data;

      setUploadResult(uploaded);

      setProgress(100);


      if (!uploaded.success || !uploaded.storage_key) {

        throw new Error(
          "Invoice upload was unsuccessful."
        );
      }

      uploadSucceeded = true;

      // --------------------------------------------
      // STEP 2: SEND DOCUMENT FOR AI EXTRACTION
      // --------------------------------------------

      setStage("extracting");

      setMessage(
        "Invoice uploaded successfully. Starting OCR and AI extraction..."
      );


      const extractionResponse =
        await api.post<ExtractionResponse>(
          "/api/v1/extraction/extract",

          {
            storage_key: uploaded.storage_key,

            content_type: uploaded.content_type,

            original_filename: uploaded.original_filename,
          },

          {
            timeout: 120000,
          }
        );


      const extracted = extractionResponse.data;


      // --------------------------------------------
      // STEP 3: CHECK DATABASE PERSISTENCE
      // --------------------------------------------

      if (
        !extracted.success ||
        !extracted.invoice_id ||
        extracted.database_status !== "saved"
      ) {

        throw new Error(
          "Extraction completed, but database persistence could not be confirmed."
        );
      }


      // --------------------------------------------
      // STEP 4: UPDATE FRONTEND
      // --------------------------------------------

      setExtractionResult(extracted);

      setStage("completed");

      setMessage(
        `Invoice processed and saved successfully! Database Invoice ID: ${extracted.invoice_id}`
      );

      setSelectedFile(null);


    } catch (err: unknown) {

      const errorMessage = getErrorMessage(
        err,
        "Invoice processing failed. Please try again."
      );


      if (uploadSucceeded) {

        setError(
          `Invoice upload may have succeeded, but processing failed: ${errorMessage}`
        );

      } else {

        setError(errorMessage);
      }

      setStage("idle");

    }
  }


  // ------------------------------------------------
  // RENDER
  // ------------------------------------------------

  return (

    <div className="mx-auto max-w-4xl space-y-6">


      {/* PAGE HEADING */}

      <div>

        <h2 className="text-2xl font-bold text-[#14243A]">
          Upload Invoice
        </h2>

        <p className="mt-1 text-sm text-[#596477]">
          Upload your invoice documents for AI-powered
          extraction and automated processing.
        </p>

      </div>


      {/* UPLOAD CARD */}

      <div className="rounded-xl border border-[#DED6C5] bg-[#FFFEFA] p-6 shadow-sm sm:p-8">


        {/* FILE DROP AREA */}

        <div className="rounded-xl border-2 border-dashed border-[#C6A15B] bg-[#F8F5EC] p-8 text-center sm:p-10">

          <div className="mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-full bg-[#EDE7D8] text-[#A9823F]">

            <FileUp size={30} />

          </div>


          <h3 className="text-lg font-semibold text-[#14243A]">
            Upload your invoice
          </h3>


          <p className="mt-2 text-sm text-[#596477]">
            Supported formats: PDF, PNG and JPG
          </p>


          <p className="mt-1 text-xs text-[#7B8798]">
            Maximum file size: 10 MB
          </p>


          <label
            className={`mt-6 inline-flex cursor-pointer items-center gap-2 rounded-lg bg-[#14243A] px-6 py-3 text-sm font-semibold text-[#FFFEFA] transition hover:bg-[#203650] ${
              processing
                ? "cursor-not-allowed opacity-50"
                : ""
            }`}
          >

            <FileUp size={18} />

            Choose File

            <input
              type="file"
              accept=".pdf,.png,.jpg,.jpeg,application/pdf,image/png,image/jpeg"
              onChange={handleFileChange}
              disabled={processing}
              className="hidden"
            />

          </label>

        </div>


        {/* SELECTED FILE */}

        {selectedFile && (

          <div className="mt-6 flex items-center justify-between rounded-lg border border-[#DED6C5] bg-[#F8F5EC] p-4">

            <div className="flex min-w-0 items-center gap-3">

              <FileText
                size={24}
                className="shrink-0 text-[#A9823F]"
              />

              <div className="min-w-0">

                <p className="break-all text-sm font-semibold text-[#14243A]">
                  {selectedFile.name}
                </p>

                <p className="text-xs text-[#596477]">
                  {(selectedFile.size / 1024).toFixed(2)} KB
                </p>

              </div>

            </div>


            <button
              type="button"
              onClick={removeFile}
              disabled={processing}
              aria-label="Remove selected file"
              className="ml-3 shrink-0 rounded-lg p-2 text-red-500 hover:bg-red-50 disabled:opacity-50"
            >

              <X size={20} />

            </button>

          </div>

        )}


        {/* PROCESSING STATUS */}

        {processing && (

          <div className="mt-6 rounded-lg border border-[#DED6C5] bg-[#F8F5EC] p-4">


            <div className="flex items-center gap-3">

              <LoaderCircle
                size={20}
                className="animate-spin text-[#A9823F]"
              />

              <div>

                <p className="text-sm font-semibold text-[#14243A]">

                  {stage === "uploading"
                    ? "Uploading invoice to MinIO..."
                    : "Running OCR and AI extraction..."}

                </p>

                <p className="text-xs text-[#596477]">

                  {stage === "uploading"
                    ? "Please wait while your document is uploaded."
                    : "Extracting invoice details and saving them to PostgreSQL."}

                </p>

              </div>

            </div>


            {stage === "uploading" && (

              <div className="mt-4">

                <div className="mb-2 flex justify-between text-sm">

                  <span className="text-[#596477]">
                    Upload progress
                  </span>

                  <span className="font-semibold text-[#14243A]">
                    {progress}%
                  </span>

                </div>


                <div className="h-2 overflow-hidden rounded-full bg-[#EDE7D8]">

                  <div
                    className="h-full rounded-full bg-[#C6A15B] transition-all"
                    style={{
                      width: `${progress}%`,
                    }}
                  />

                </div>

              </div>

            )}

          </div>

        )}


        {/* ERROR MESSAGE */}

        {error && (

          <div className="mt-6 flex items-start gap-3 rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">

            <AlertCircle
              size={20}
              className="shrink-0"
            />

            <p>{error}</p>

          </div>

        )}


        {/* SUCCESS MESSAGE */}

        {message && !error && (

          <div className="mt-6 flex items-start gap-3 rounded-lg border border-[#C6A15B] bg-[#F8F5EC] p-4 text-sm text-[#14243A]">

            <CheckCircle
              size={20}
              className="shrink-0 text-[#A9823F]"
            />

            <p>{message}</p>

          </div>

        )}


        {/* UPLOAD DETAILS */}

        {uploadResult && (

          <div className="mt-6 rounded-lg border border-[#DED6C5] bg-[#FFFEFA] p-4">

            <h4 className="font-semibold text-[#14243A]">
              Document Storage Details
            </h4>


            <div className="mt-3 space-y-2 break-all text-sm text-[#596477]">

              <p>
                <strong className="text-[#14243A]">
                  File ID:
                </strong>{" "}
                {uploadResult.file_id}
              </p>

              <p>
                <strong className="text-[#14243A]">
                  Original filename:
                </strong>{" "}
                {uploadResult.original_filename}
              </p>

              <p>
                <strong className="text-[#14243A]">
                  Bucket:
                </strong>{" "}
                {uploadResult.bucket}
              </p>

              <p>
                <strong className="text-[#14243A]">
                  Storage key:
                </strong>{" "}
                {uploadResult.storage_key}
              </p>

            </div>

          </div>

        )}


        {/* EXTRACTION RESULT */}

        {extractionResult && (

          <div className="mt-6 rounded-xl border border-[#C6A15B] bg-[#FFFEFA] p-5">


            <div className="flex items-center gap-3">

              <div className="flex h-11 w-11 items-center justify-center rounded-full bg-[#EDE7D8] text-[#A9823F]">

                <BrainCircuit size={23} />

              </div>


              <div>

                <h3 className="font-bold text-[#14243A]">
                  AI Extraction Completed
                </h3>

                <p className="text-xs text-[#596477]">
                  Invoice information saved successfully.
                </p>

              </div>

            </div>

            {/* WORKFLOW STATUS */}

<div className="mt-4 rounded-lg border border-[#DED6C5] bg-[#F8F5EC] p-4">

  <p className="text-xs text-[#596477]">
    Invoice Workflow Status
  </p>

  <p className="mt-1 font-semibold text-[#14243A]">
    {extractionResult.invoice_status
      ?.replaceAll("_", " ")
      .replace(/\b\w/g, (letter) => letter.toUpperCase()) ||
      "Status unavailable"}
  </p>

  <p className="mt-1 text-xs text-[#596477]">
    {extractionResult.vendor_approved
      ? "Vendor is approved. Invoice can proceed through the review workflow."
      : "Vendor approval is required before invoice approval."}
  </p>

</div>


            {/* DATABASE ID */}

            <div className="mt-5 flex items-center gap-3 rounded-lg bg-[#F8F5EC] p-4">

              <Database
                size={22}
                className="text-[#A9823F]"
              />

              <div>

                <p className="text-xs text-[#596477]">
                  PostgreSQL Invoice ID
                </p>

                <p className="font-bold text-[#14243A]">
                  #{extractionResult.invoice_id}
                </p>

              </div>

            </div>


            {/* EXTRACTED INFORMATION */}

            <div className="mt-5">

              <h4 className="mb-3 font-semibold text-[#14243A]">
                Extracted Invoice Information
              </h4>


              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">


                <div>

                  <p className="text-xs text-[#596477]">
                    Vendor
                  </p>

                  <p className="mt-1 font-semibold text-[#14243A]">
                    {extractionResult.extracted_data.vendor_name || "Not available"}
                  </p>

                </div>


                <div>

                  <p className="text-xs text-[#596477]">
                    Invoice Number
                  </p>

                  <p className="mt-1 font-semibold text-[#14243A]">
                    {extractionResult.extracted_data.invoice_number || "Not available"}
                  </p>

                </div>


                <div>

                  <p className="text-xs text-[#596477]">
                    Invoice Date
                  </p>

                  <p className="mt-1 font-semibold text-[#14243A]">
                    {extractionResult.extracted_data.invoice_date || "Not available"}
                  </p>

                </div>


                <div>

                  <p className="text-xs text-[#596477]">
                    Currency
                  </p>

                  <p className="mt-1 font-semibold text-[#14243A]">
                    {extractionResult.extracted_data.currency || "INR"}
                  </p>

                </div>


                <div>

                  <p className="text-xs text-[#596477]">
                    Subtotal
                  </p>

                  <p className="mt-1 font-semibold text-[#14243A]">
                    {formatAmount(
                      extractionResult.extracted_data.subtotal,
                      extractionResult.extracted_data.currency || "INR"
                    )}
                  </p>

                </div>


                <div>

                  <p className="text-xs text-[#596477]">
                    Tax Amount
                  </p>

                  <p className="mt-1 font-semibold text-[#14243A]">
                    {formatAmount(
                      extractionResult.extracted_data.tax_amount,
                      extractionResult.extracted_data.currency || "INR"
                    )}
                  </p>

                </div>

              </div>


              {/* TOTAL */}

              <div className="mt-5 rounded-lg bg-[#14243A] p-4">

                <p className="text-xs text-[#EDE7D8]">
                  Total Invoice Amount
                </p>

                <p className="mt-1 text-xl font-bold text-[#DCC28C]">

                  {formatAmount(
                    extractionResult.extracted_data.total_amount,
                    extractionResult.extracted_data.currency || "INR"
                  )}

                </p>

              </div>

            </div>


            {/* LINE ITEMS */}

            {extractionResult.extracted_data.line_items &&
              extractionResult.extracted_data.line_items.length > 0 && (

              <div className="mt-6">

                <h4 className="mb-3 font-semibold text-[#14243A]">
                  Extracted Line Items
                </h4>


                <div className="overflow-x-auto rounded-lg border border-[#DED6C5]">

                  <table className="w-full text-left text-sm">

                    <thead className="bg-[#F8F5EC] text-[#14243A]">

                      <tr>

                        <th className="p-3">
                          Description
                        </th>

                        <th className="p-3">
                          Quantity
                        </th>

                        <th className="p-3">
                          Amount
                        </th>

                      </tr>

                    </thead>


                    <tbody>

                      {extractionResult.extracted_data.line_items.map(
                        (item, index) => (

                          <tr
                            key={index}
                            className="border-t border-[#EDE7D8]"
                          >

                            <td className="p-3 text-[#14243A]">
                              {item.description}
                            </td>

                            <td className="p-3 text-[#596477]">
                              {item.quantity ?? "-"}
                            </td>

                            <td className="p-3 font-medium text-[#14243A]">
                              {formatAmount(
                                item.amount,
                                extractionResult.extracted_data.currency || "INR"
                              )}
                            </td>

                          </tr>

                        )
                      )}

                    </tbody>

                  </table>

                </div>

              </div>

            )}


            {/* CONFIDENCE */}

            {extractionResult.extracted_data.confidence && (

              <div className="mt-5">

                <h4 className="mb-3 font-semibold text-[#14243A]">
                  AI Extraction Confidence
                </h4>


                <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">

                  {Object.entries(
                    extractionResult.extracted_data.confidence
                  ).map(([field, value]) => (

                    <div
                      key={field}
                      className="rounded-lg bg-[#F8F5EC] p-3"
                    >

                      <p className="text-xs capitalize text-[#596477]">
                        {field.replaceAll("_", " ")}
                      </p>

                      <p className="mt-1 font-bold text-[#14243A]">
                        {Math.round(value * 100)}%
                      </p>

                    </div>

                  ))}

                </div>

              </div>

            )}

          </div>

        )}


        {/* ACTION BUTTON */}

        <button
          type="button"
          onClick={handleUpload}
          disabled={!selectedFile || processing}
          className="mt-6 flex w-full items-center justify-center gap-2 rounded-lg bg-[#14243A] px-6 py-3 text-sm font-semibold text-[#FFFEFA] transition hover:bg-[#203650] disabled:cursor-not-allowed disabled:opacity-50"
        >

          {processing ? (

            <>

              <LoaderCircle
                size={18}
                className="animate-spin"
              />

              {stage === "uploading"
                ? "Uploading..."
                : "Extracting and Saving..."}

            </>

          ) : stage === "completed" ? (

            <>

              <RefreshCw size={18} />

              Upload Another Invoice

            </>

          ) : (

            <>

              <FileUp size={18} />

              Upload & Extract Invoice

            </>

          )}

        </button>

      </div>

    </div>
  );
}
