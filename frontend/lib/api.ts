export const API_URL =
  (process.env.NEXT_PUBLIC_API_URL?.trim() ||
    process.env.NEXT_PUBLIC_API_BASE_URL?.trim() ||
    process.env.NEXT_PUBLIC_BACKEND_URL?.trim() ||
    "http://127.0.0.1:8000").replace(/\/+$/, "");

export type ApiErrorCode =
  | "TG_ERR_OFFLINE"
  | "TG_ERR_ANALYZE_FAILED"
  | "TG_ERR_BAD_RESPONSE";

export async function getServiceStatus(): Promise<"online" | "offline"> {
  try {
    const res = await fetch(`${API_URL}/health`, { cache: "no-store" });
    return res.ok ? "online" : "offline";
  } catch {
    return "offline";
  }
}

export async function analyzeTender(tender: any) {
  const src = tender?.source;
  const specText = String(tender?.spec_text ?? "");
  const items = Array.isArray(tender?.items) ? tender.items : [];

  const needsExtraction =
    src?.type === "upload" || src?.type === "link"
      ? specText.trim().length < 40 || items.length === 0
      : false;

  if (needsExtraction) {
    const extracted = await extractDraftFromSource(src, {
      title: tender?.title ?? null,
      category: tender?.category ?? null,
      region: tender?.region ?? null,
      currency: tender?.currency ?? "KZT",
    });

    const merged = {
      ...tender,
      tender_title: extracted?.tender_title ?? tender?.title ?? null,
      title: extracted?.tender_title ?? tender?.title ?? null,
      category: extracted?.category ?? tender?.category ?? null,
      region: extracted?.region ?? tender?.region ?? null,
      currency: extracted?.currency ?? tender?.currency ?? "KZT",
      spec_text: extracted?.spec_text ?? tender?.spec_text ?? "",
      items: extracted?.items ?? tender?.items ?? [],
      bids: extracted?.bids ?? tender?.bids ?? [],
    };

    // Ensure File never goes through JSON
    if (merged?.source?.type === "upload") {
      merged.source = { type: "upload", value: merged?.source?.value ?? null };
    }

    return postJson(`${API_URL}/analyze`, merged);
  }

  // Ensure File never goes through JSON
  const safeTender =
    src?.type === "upload"
      ? { ...tender, source: { type: "upload", value: src?.value ?? null } }
      : tender;

  return postJson(`${API_URL}/analyze`, safeTender);
}

async function postJson(url: string, payload: any) {
  let res: Response;
  try {
    res = await fetch(url, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "Cache-Control": "no-store",
      },
      cache: "no-store",
      body: JSON.stringify(payload),
    });
  } catch {
    throw new Error("TG_ERR_OFFLINE");
  }
  if (!res.ok) throw new Error("TG_ERR_ANALYZE_FAILED");
  try {
    return await res.json();
  } catch {
    throw new Error("TG_ERR_BAD_RESPONSE");
  }
}

export async function fetchDemo() {
  try {
    const res = await fetch(`${API_URL}/demo`, { cache: "no-store" });
    if (!res.ok) throw new Error();
    return await res.json();
  } catch {
    throw new Error("TG_ERR_OFFLINE");
  }
}

export async function extractDraftFromSource(source: any, meta?: any) {
  if (!source?.type) throw new Error("TG_ERR_ANALYZE_FAILED");

  if (source.type === "text") {
    return postJson(`${API_URL}/extract/text`, {
      text: String(source.value || ""),
      tender_title: meta?.title ?? null,
      category: meta?.category ?? null,
      region: meta?.region ?? null,
      currency: meta?.currency ?? "KZT",
    });
  }

  if (source.type === "link") {
    return postJson(`${API_URL}/extract/url`, {
      url: String(source.value || ""),
      tender_title: meta?.title ?? null,
      category: meta?.category ?? null,
      region: meta?.region ?? null,
      currency: meta?.currency ?? "KZT",
    });
  }

  if (source.type === "upload") {
    const file: File | null = source.file ?? null;
    if (!file) throw new Error("TG_ERR_ANALYZE_FAILED");

    const form = new FormData();
    form.append("file", file);
    if (meta?.title) form.append("tender_title", meta.title);
    if (meta?.category) form.append("category", meta.category);
    if (meta?.region) form.append("region", meta.region);
    if (meta?.currency) form.append("currency", meta.currency);

    let res: Response;
    try {
      res = await fetch(`${API_URL}/extract/file`, {
        method: "POST",
        body: form,
        cache: "no-store",
        headers: { "Cache-Control": "no-store" },
      });
    } catch {
      throw new Error("TG_ERR_OFFLINE");
    }
    if (!res.ok) throw new Error("TG_ERR_ANALYZE_FAILED");
    try {
      return await res.json();
    } catch {
      throw new Error("TG_ERR_BAD_RESPONSE");
    }
  }

  throw new Error("TG_ERR_ANALYZE_FAILED");
}

export async function analyzeFromDraft(draft: any) {
  return analyzeTender(draft);
}