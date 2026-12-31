import React, { useEffect, useState } from "react";
import {
  ArrowLeft,
  BarChart3,
  Binary,
  BookOpen,
  Compass,
  Feather,
  Home,
  Loader2,
  RefreshCw,
  Search,
  Sparkles,
} from "lucide-react";
import {
  fetchCategories,
  fetchFeaturedPoetry,
  fetchHealth,
  fetchPoetryDetail,
  fetchRecommendations,
  fetchStatistics,
  searchPoetry,
} from "./api";

const SAMPLE_SINDHI_QUERIES = ["الله", "سڄڻ", "مارئي", "سسئي", "سھڻي", "عشق"];

function PoetryCard({ item, onSelect, extraFooter = null }) {
  return (
    <article className="poetry-card" onClick={() => onSelect(item.id)}>
      <div>
        <div className="card-meta-top">
          <span className="badge badge-crimson sindhi-text" lang="sd">
            {item.poetry_type}
          </span>
          {item.melody && (
            <span className="badge badge-indigo sindhi-text" lang="sd">
              {item.melody}
            </span>
          )}
        </div>

        <p className="verse-preview sindhi-text" lang="sd">
          {item.poetry_text}
        </p>

        {extraFooter}
      </div>

      <div className="card-footer">
        <span className="sindhi-text" lang="sd">
          {item.compiler || "شاهه جو رسالو"}
        </span>
        <span>
          {item.chapter ? `Ch ${item.chapter}` : "Verse"}
          {item.chapter_verse ? `.${item.chapter_verse}` : ""} • #{item.id}
        </span>
      </div>
    </article>
  );
}

export default function App() {
  const [view, setView] = useState("home"); // "home" | "search" | "detail"
  const [selectedId, setSelectedId] = useState(null);

  // Global metadata & home state
  const [health, setHealth] = useState(null);
  const [stats, setStats] = useState(null);
  const [categories, setCategories] = useState([]);
  const [melodies, setMelodies] = useState([]);
  const [featured, setFeatured] = useState([]);
  const [homeLoading, setHomeLoading] = useState(true);
  const [homeError, setHomeError] = useState("");

  // Home quick search input
  const [heroQuery, setHeroQuery] = useState("");
  const [heroCategory, setHeroCategory] = useState("");

  // Search view state
  const [searchQuery, setSearchQuery] = useState("");
  const [searchCategory, setSearchCategory] = useState("");
  const [searchMelody, setSearchMelody] = useState("");
  const [searchPage, setSearchPage] = useState(1);
  const [searchResult, setSearchResult] = useState(null);
  const [searchLoading, setSearchLoading] = useState(false);
  const [searchError, setSearchError] = useState("");

  // Detail & Recommendations state
  const [detailItem, setDetailItem] = useState(null);
  const [recLimit, setRecLimit] = useState(6);
  const [recommendations, setRecommendations] = useState([]);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailError, setDetailError] = useState("");

  const loadInitialData = async () => {
    setHomeLoading(true);
    setHomeError("");
    try {
      const [h, st, cats, feat] = await Promise.all([
        fetchHealth(),
        fetchStatistics(),
        fetchCategories(),
        fetchFeaturedPoetry(),
      ]);
      setHealth(h);
      setStats(st);
      setCategories(cats.categories || []);
      setMelodies(cats.melodies || []);
      setFeatured(feat.items || []);
    } catch (err) {
      setHomeError(err.message || "Could not connect to FastAPI backend.");
    } finally {
      setHomeLoading(false);
    }
  };

  useEffect(() => {
    loadInitialData();
  }, []);

  const runSearch = async ({
    q = searchQuery,
    category = searchCategory,
    melody = searchMelody,
    page = 1,
  }) => {
    setSearchLoading(true);
    setSearchError("");
    try {
      const data = await searchPoetry({ q, category, melody, page, limit: 12 });
      setSearchResult(data);
      setSearchPage(data.page);
    } catch (err) {
      setSearchError(err.message || "Search request failed.");
    } finally {
      setSearchLoading(false);
    }
  };

  const openSearchView = (opts = {}) => {
    const q = opts.q !== undefined ? opts.q : searchQuery;
    const category = opts.category !== undefined ? opts.category : searchCategory;
    const melody = opts.melody !== undefined ? opts.melody : searchMelody;
    setSearchQuery(q);
    setSearchCategory(category);
    setSearchMelody(melody);
    setView("search");
    runSearch({ q, category, melody, page: 1 });
  };

  const openDetailView = async (id, limit = recLimit) => {
    setSelectedId(id);
    setView("detail");
    setDetailLoading(true);
    setDetailError("");
    window.scrollTo({ top: 0, behavior: "smooth" });
    try {
      const [item, recData] = await Promise.all([
        fetchPoetryDetail(id),
        fetchRecommendations(id, limit),
      ]);
      setDetailItem(item);
      setRecommendations(recData.recommendations || []);
    } catch (err) {
      setDetailError(err.message || "Failed to load poetry details.");
    } finally {
      setDetailLoading(false);
    }
  };

  const handleRecLimitChange = async (newLimit) => {
    setRecLimit(newLimit);
    if (selectedId === null) return;
    setDetailLoading(true);
    try {
      const recData = await fetchRecommendations(selectedId, newLimit);
      setRecommendations(recData.recommendations || []);
    } catch (err) {
      setDetailError(err.message || "Failed to reload recommendations.");
    } finally {
      setDetailLoading(false);
    }
  };

  const handleHeroSubmit = (e) => {
    e.preventDefault();
    openSearchView({ q: heroQuery, category: heroCategory, melody: "" });
  };

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    runSearch({ q: searchQuery, category: searchCategory, melody: searchMelody, page: 1 });
  };

  return (
    <div>
      <div className="ajrak-strip" />
      <header className="navbar">
        <div className="navbar-inner">
          <button
            type="button"
            className="brand"
            onClick={() => setView("home")}
            aria-label="Go to Home"
          >
            <span className="brand-motif">
              <Feather size={20} color="#FAF6F0" />
            </span>
            <span>
              <div className="brand-title">Shah Jo Risalo</div>
              <div className="brand-sub">Sindhi Poetry Search &amp; Recommendation System</div>
            </span>
          </button>

          <nav className="nav-links">
            <button
              type="button"
              className={`nav-btn ${view === "home" ? "active" : ""}`}
              onClick={() => setView("home")}
            >
              <Home size={16} /> Home
            </button>
            <button
              type="button"
              className={`nav-btn ${view === "search" ? "active" : ""}`}
              onClick={() => {
                setView("search");
                if (!searchResult) {
                  runSearch({ q: "", category: "", melody: "", page: 1 });
                }
              }}
            >
              <Search size={16} /> Search Poetry
            </button>
            {selectedId !== null && (
              <button
                type="button"
                className={`nav-btn ${view === "detail" ? "active" : ""}`}
                onClick={() => setView("detail")}
              >
                <BookOpen size={16} /> Verse #{selectedId}
              </button>
            )}
          </nav>
        </div>
      </header>

      <main className="container">
        {homeError && (
          <div className="error-box">
            <span>
              <strong>Backend Connection Error:</strong> {homeError} (Make sure FastAPI is running on{" "}
              <code>http://127.0.0.1:8000</code>.)
            </span>
            <button type="button" className="btn-secondary" onClick={loadInitialData}>
              <RefreshCw size={15} /> Retry
            </button>
          </div>
        )}

        {/* HOME VIEW */}
        {view === "home" && (
          <>
            <section className="hero">
              <div className="hero-content">
                <div className="hero-badge">
                  <Sparkles size={14} /> Data Structures Project • Manual Binary Search &amp; TF-IDF
                  Recommendations
                </div>
                <h1>Explore the Timeless Sindhi Poetry of Shah Abdul Latif Bhittai</h1>
                <p>
                  Search across {stats ? stats.clean_rows.toLocaleString() : "43,857"} authentic Bait (
                  <span className="sindhi-text" lang="sd">
                    بيت
                  </span>
                  ) and Waee (
                  <span className="sindhi-text" lang="sd">
                    وائي
                  </span>
                  ) verses from <em>Shah Jo Risalo</em>, filter categories using manual Binary Search,
                  and discover related poetry with TF-IDF cosine similarity.
                </p>

                <form className="hero-search-form" onSubmit={handleHeroSubmit}>
                  <input
                    type="text"
                    className="input-sindhi"
                    dir="auto"
                    placeholder="سنڌي لفظ لکو (مثال: الله، سڄڻ، مارئي، سسئي)..."
                    value={heroQuery}
                    onChange={(e) => setHeroQuery(e.target.value)}
                  />
                  <select
                    className="select-field sindhi-text"
                    value={heroCategory}
                    onChange={(e) => setHeroCategory(e.target.value)}
                    aria-label="Category Filter"
                  >
                    <option value="">All Categories</option>
                    {categories.map((cat) => (
                      <option key={cat.name} value={cat.name}>
                        {cat.name} ({cat.label_en})
                      </option>
                    ))}
                  </select>
                  <button type="submit" className="btn-primary">
                    <Search size={17} /> Search
                  </button>
                </form>

                <div className="chip-row">
                  <span className="chip-label">Try Sindhi keywords:</span>
                  {SAMPLE_SINDHI_QUERIES.map((kw) => (
                    <button
                      key={kw}
                      type="button"
                      className="chip-btn"
                      onClick={() => openSearchView({ q: kw, category: "", melody: "" })}
                    >
                      {kw}
                    </button>
                  ))}
                </div>
              </div>
            </section>

            {/* Dataset Statistics */}
            <section>
              <div className="section-header">
                <h2>
                  <BarChart3 size={22} color="#9b1b30" /> Dataset Statistics (Real CSV Metrics)
                </h2>
                {health && (
                  <span className="badge badge-success">
                    API Online • {health.records_count.toLocaleString()} Active Records
                  </span>
                )}
              </div>

              {homeLoading && !stats ? (
                <div className="status-box">
                  <Loader2 size={24} className="spin" /> Loading dataset statistics...
                </div>
              ) : stats ? (
                <>
                  <div className="stats-grid">
                    <div className="stat-card">
                      <div className="stat-label">Original CSV Rows</div>
                      <div className="stat-value">{stats.total_rows.toLocaleString()}</div>
                      <div className="stat-sub">
                        {stats.clean_rows.toLocaleString()} clean • {stats.duplicate_rows} duplicates
                      </div>
                    </div>
                    <div className="stat-card crimson">
                      <div className="stat-label">
                        Category 1: <span className="sindhi-text">بيت</span> (Bait)
                      </div>
                      <div className="stat-value">
                        {stats.categories[0]?.count.toLocaleString()}
                      </div>
                      <div className="stat-sub">{stats.categories[0]?.percentage}% of dataset</div>
                    </div>
                    <div className="stat-card">
                      <div className="stat-label">
                        Category 2: <span className="sindhi-text">وائي</span> (Waee)
                      </div>
                      <div className="stat-value">
                        {stats.categories[1]?.count.toLocaleString()}
                      </div>
                      <div className="stat-sub">
                        {stats.categories[1]?.percentage}% • Imbalance {stats.imbalance_ratio}:1
                      </div>
                    </div>
                    <div className="stat-card crimson">
                      <div className="stat-label">Surs (Melodies) &amp; Compilers</div>
                      <div className="stat-value">{stats.unique_melodies}</div>
                      <div className="stat-sub">{stats.unique_compilers} scholarly compilers</div>
                    </div>
                  </div>

                  <div className="panel" style={{ marginTop: "1rem" }}>
                    <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "0.5rem" }}>
                      <strong>Class Imbalance &amp; SMOTE Balancing Summary (Training Features Only)</strong>
                      <span style={{ fontSize: "0.85rem", color: "var(--ink-muted)" }}>
                        80/20 Stratified Split ({stats.smote_summary.train_size.toLocaleString()} Train /{" "}
                        {stats.smote_summary.test_size.toLocaleString()} Test)
                      </span>
                    </div>
                    <div className="smote-bars">
                      <div>
                        <div style={{ fontSize: "0.88rem", display: "flex", justifyContent: "space-between" }}>
                          <span>Before SMOTE (Train Set)</span>
                          <span>
                            بيت: {stats.smote_summary.before_smote["بيت"].toLocaleString()} | وائي:{" "}
                            {stats.smote_summary.before_smote["وائي"].toLocaleString()}
                          </span>
                        </div>
                        <div className="bar-track">
                          <div className="bar-fill" style={{ width: "94.17%" }} />
                        </div>
                        <div className="bar-track">
                          <div className="bar-fill crimson" style={{ width: "5.83%" }} />
                        </div>
                      </div>
                      <div>
                        <div style={{ fontSize: "0.88rem", display: "flex", justifyContent: "space-between" }}>
                          <span>After SMOTE (Train Set = 66,076)</span>
                          <span>
                            بيت: {stats.smote_summary.after_smote["بيت"].toLocaleString()} | وائي:{" "}
                            {stats.smote_summary.after_smote["وائي"].toLocaleString()}
                          </span>
                        </div>
                        <div className="bar-track">
                          <div className="bar-fill" style={{ width: "100%" }} />
                        </div>
                        <div className="bar-track">
                          <div className="bar-fill crimson" style={{ width: "100%" }} />
                        </div>
                      </div>
                    </div>
                  </div>
                </>
              ) : null}
            </section>

            {/* Featured Poetry */}
            <section>
              <div className="section-header">
                <h2>
                  <Compass size={22} color="#1c3a6e" /> Featured Poetry from Shah Jo Risalo
                </h2>
                <button
                  type="button"
                  className="btn-secondary"
                  onClick={() => openSearchView({ q: "", category: "", melody: "" })}
                >
                  Browse All {stats ? stats.clean_rows.toLocaleString() : ""} Verses →
                </button>
              </div>

              {homeLoading && featured.length === 0 ? (
                <div className="status-box">Loading featured verses...</div>
              ) : (
                <div className="cards-grid">
                  {featured.map((item) => (
                    <PoetryCard key={item.id} item={item} onSelect={(id) => openDetailView(id)} />
                  ))}
                </div>
              )}
            </section>
          </>
        )}

        {/* SEARCH VIEW */}
        {view === "search" && (
          <section>
            <div className="section-header">
              <h2>
                <Search size={22} color="#9b1b30" /> Search &amp; Filter Sindhi Poetry
              </h2>
              <button type="button" className="btn-secondary" onClick={() => setView("home")}>
                <ArrowLeft size={15} /> Back to Home
              </button>
            </div>

            <form className="panel" onSubmit={handleSearchSubmit}>
              <div className="filter-grid">
                <input
                  type="text"
                  className="input-sindhi"
                  dir="auto"
                  placeholder="سنڌي لفظ ڳوليو (مثال: سڄڻ، الله، پيار، واٽ)..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                />

                <select
                  className="select-field sindhi-text"
                  value={searchCategory}
                  onChange={(e) => {
                    const nextCat = e.target.value;
                    setSearchCategory(nextCat);
                    runSearch({ q: searchQuery, category: nextCat, melody: searchMelody, page: 1 });
                  }}
                >
                  <option value="">All Categories (بيت / وائي)</option>
                  {categories.map((c) => (
                    <option key={c.name} value={c.name}>
                      {c.name} ({c.count.toLocaleString()})
                    </option>
                  ))}
                </select>

                <select
                  className="select-field sindhi-text"
                  value={searchMelody}
                  onChange={(e) => {
                    const nextMel = e.target.value;
                    setSearchMelody(nextMel);
                    runSearch({ q: searchQuery, category: searchCategory, melody: nextMel, page: 1 });
                  }}
                >
                  <option value="">All Surs / Melodies ({melodies.length})</option>
                  {melodies.map((m) => (
                    <option key={m.name} value={m.name}>
                      {m.name} ({m.count})
                    </option>
                  ))}
                </select>

                <button type="submit" className="btn-primary">
                  <Search size={16} /> Search
                </button>
              </div>

              <div className="chip-row" style={{ marginTop: "0.75rem" }}>
                <span style={{ fontSize: "0.82rem", color: "var(--ink-muted)" }}>Quick keywords:</span>
                {SAMPLE_SINDHI_QUERIES.map((kw) => (
                  <button
                    key={kw}
                    type="button"
                    className="chip-btn-light"
                    onClick={() => {
                      setSearchQuery(kw);
                      runSearch({ q: kw, category: searchCategory, melody: searchMelody, page: 1 });
                    }}
                  >
                    {kw}
                  </button>
                ))}
                {(searchQuery || searchCategory || searchMelody) && (
                  <button
                    type="button"
                    className="btn-secondary"
                    style={{ padding: "0.25rem 0.7rem", fontSize: "0.82rem" }}
                    onClick={() => {
                      setSearchQuery("");
                      setSearchCategory("");
                      setSearchMelody("");
                      runSearch({ q: "", category: "", melody: "", page: 1 });
                    }}
                  >
                    Clear Filters
                  </button>
                )}
              </div>
            </form>

            {searchError && (
              <div className="error-box">
                <span>{searchError}</span>
              </div>
            )}

            {searchResult && (
              <div className="algo-banner">
                <span>
                  Found <strong>{searchResult.total.toLocaleString()}</strong> matching records • Page{" "}
                  <strong>{searchResult.page}</strong> of{" "}
                  <strong>{searchResult.total_pages.toLocaleString()}</strong>
                </span>
                <span className="badge badge-indigo">
                  <Binary size={14} />{" "}
                  {searchResult.binary_search_used
                    ? `Manual Binary Search active (${searchResult.binary_search_comparisons} comparisons)`
                    : "Select Category or Sur to trigger Manual Binary Search"}
                </span>
              </div>
            )}

            {searchLoading ? (
              <div className="status-box">Searching Sindhi poetry corpus...</div>
            ) : searchResult && searchResult.items.length === 0 ? (
              <div className="status-box">
                No matching verses found. Try another Sindhi keyword or clear the filters.
              </div>
            ) : searchResult ? (
              <>
                <div className="cards-grid">
                  {searchResult.items.map((item) => (
                    <PoetryCard key={item.id} item={item} onSelect={(id) => openDetailView(id)} />
                  ))}
                </div>

                <div className="pagination">
                  <button
                    type="button"
                    className="btn-secondary"
                    disabled={searchPage <= 1}
                    onClick={() =>
                      runSearch({
                        q: searchQuery,
                        category: searchCategory,
                        melody: searchMelody,
                        page: searchPage - 1,
                      })
                    }
                  >
                    ← Previous
                  </button>
                  <span style={{ fontSize: "0.92rem", fontWeight: 600 }}>
                    Page {searchResult.page} of {searchResult.total_pages.toLocaleString()}
                  </span>
                  <button
                    type="button"
                    className="btn-secondary"
                    disabled={searchPage >= searchResult.total_pages}
                    onClick={() =>
                      runSearch({
                        q: searchQuery,
                        category: searchCategory,
                        melody: searchMelody,
                        page: searchPage + 1,
                      })
                    }
                  >
                    Next →
                  </button>
                </div>
              </>
            ) : null}
          </section>
        )}

        {/* POETRY DETAILS & RECOMMENDATIONS VIEW */}
        {view === "detail" && (
          <section>
            <div className="section-header">
              <h2>
                <BookOpen size={22} color="#9b1b30" /> Poetry Details &amp; Recommendations
              </h2>
              <div style={{ display: "flex", gap: "0.5rem" }}>
                <button type="button" className="btn-secondary" onClick={() => setView("search")}>
                  <ArrowLeft size={15} /> Back to Search
                </button>
                <button type="button" className="btn-secondary" onClick={() => setView("home")}>
                  <Home size={15} /> Home
                </button>
              </div>
            </div>

            {detailError && (
              <div className="error-box">
                <span>{detailError}</span>
              </div>
            )}

            {detailLoading && !detailItem ? (
              <div className="status-box">Loading verse and computing TF-IDF recommendations...</div>
            ) : detailItem ? (
              <>
                <div className="detail-box">
                  <div className="card-meta-top">
                    <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
                      <span className="badge badge-crimson sindhi-text" lang="sd">
                        صنف: {detailItem.poetry_type}
                      </span>
                      {detailItem.melody && (
                        <span className="badge badge-indigo sindhi-text" lang="sd">
                          سُر: {detailItem.melody}
                        </span>
                      )}
                    </div>
                    <span style={{ fontSize: "0.86rem", color: "var(--ink-muted)" }}>
                      Record ID #{detailItem.id}
                    </span>
                  </div>

                  <div className="detail-verse sindhi-text" lang="sd">
                    {detailItem.poetry_text}
                  </div>

                  <div className="meta-pills">
                    <span className="reason-tag">
                      <strong>Chapter (داستان):</strong>{" "}
                      {detailItem.chapter !== null ? detailItem.chapter : "Not specified"}
                    </span>
                    <span className="reason-tag">
                      <strong>Verse No:</strong>{" "}
                      {detailItem.chapter_verse !== null ? detailItem.chapter_verse : "Not specified"}
                    </span>
                    <span className="reason-tag sindhi-text" lang="sd">
                      <strong>مرتب ڪندڙ:</strong> {detailItem.compiler || "Not specified"}
                    </span>
                  </div>

                  {detailItem.explanation ? (
                    <div className="explanation-box">
                      <strong style={{ color: "var(--indigo-deep)" }}>
                        Explanation / Meaning (<span className="sindhi-text">تشريح</span>):
                      </strong>
                      <p className="sindhi-text" lang="sd" style={{ margin: "0.35rem 0 0" }}>
                        {detailItem.explanation}
                      </p>
                    </div>
                  ) : (
                    <p style={{ marginTop: "0.9rem", fontSize: "0.88rem", color: "var(--ink-muted)" }}>
                      No explanation text is recorded for this verse in the original dataset.
                    </p>
                  )}
                </div>

                <div className="section-header">
                  <h2>
                    <Sparkles size={22} color="#1c3a6e" /> Related Poetry Recommendations
                  </h2>
                  <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
                    <label htmlFor="rec-count" style={{ fontSize: "0.9rem", fontWeight: 500 }}>
                      Recommendations:
                    </label>
                    <select
                      id="rec-count"
                      className="select-field"
                      style={{ minWidth: "88px", padding: "0.45rem 0.65rem" }}
                      value={recLimit}
                      onChange={(e) => handleRecLimitChange(Number(e.target.value))}
                    >
                      <option value={3}>3</option>
                      <option value={6}>6</option>
                      <option value={9}>9</option>
                      <option value={12}>12</option>
                    </select>
                  </div>
                </div>

                {detailLoading ? (
                  <div className="status-box">Refreshing recommendations...</div>
                ) : recommendations.length === 0 ? (
                  <div className="status-box">No related recommendations found.</div>
                ) : (
                  <div className="cards-grid">
                    {recommendations.map((rec) => (
                      <PoetryCard
                        key={rec.id}
                        item={rec}
                        onSelect={(id) => openDetailView(id)}
                        extraFooter={
                          <div style={{ marginTop: "0.6rem" }}>
                            <div style={{ fontSize: "0.78rem", fontWeight: 600, color: "var(--indigo-deep)" }}>
                              Why related:
                            </div>
                            <div className="reasons-list">
                              {(rec.reasons || []).map((reason, idx) => (
                                <span key={idx} className="reason-tag sindhi-text" lang="sd">
                                  {reason}
                                </span>
                              ))}
                            </div>
                          </div>
                        }
                      />
                    ))}
                  </div>
                )}
              </>
            ) : null}
          </section>
        )}
      </main>

      <footer className="footer">
        Shah Jo Risalo • Sindhi Poetry Search &amp; Recommendation System • Powered by Python, FastAPI,
        Manual Binary Search, TF-IDF &amp; React
      </footer>
    </div>
  );
}
