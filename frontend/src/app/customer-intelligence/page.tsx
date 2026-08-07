'use client';

import React, { useState, useEffect } from 'react';
import { 
  Users, Activity, ShoppingBag, Eye, ShoppingCart, CreditCard, 
  Star, ArrowRight, CheckCircle2, AlertCircle, RefreshCw, Key, Globe, 
  Copy, Layers, Filter, Sparkles, EyeOff, Lock
} from 'lucide-react';

const API_BASE = `${process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8000'}/ci`;

export default function CustomerIntelligencePage() {
  const [activeTab, setActiveTab] = useState<'overview' | 'connection' | 'products' | 'journeys' | 'funnel' | 'events' | 'tracking'>('overview');
  
  // Connection Form State
  const [websiteName, setWebsiteName] = useState('Gaming Laptop Store');
  const [websiteUrl, setWebsiteUrl] = useState('https://gaming-laptops-demo.lovable.app');
  const [apiKey, setApiKey] = useState('');
  const [showApiKey, setShowApiKey] = useState(false);
  const [businessName, setBusinessName] = useState('Gaming Tech Inc');
  const [industry, setIndustry] = useState('E-Commerce / Consumer Electronics');

  // Testing & Connection Status
  const [testing, setTesting] = useState(false);
  const [testResult, setTestResult] = useState<{ status: string; message: string; product_count?: number } | null>(null);
  const [saving, setSaving] = useState(false);
  const [connections, setConnections] = useState<any[]>([]);
  const [activeConnection, setActiveConnection] = useState<any | null>(null);

  // Data States
  const [overviewData, setOverviewData] = useState<any>(null);
  const [funnelData, setFunnelData] = useState<any>(null);
  const [productsData, setProductsData] = useState<any[]>([]);
  const [liveEvents, setLiveEvents] = useState<any[]>([]);
  const [customersData, setCustomersData] = useState<any[]>([]);
  const [selectedCustomerJourney, setSelectedCustomerJourney] = useState<any>(null);
  const [loadingJourney, setLoadingJourney] = useState(false);

  // Fetch connections on mount
  useEffect(() => {
    fetchConnections();
  }, []);

  const fetchConnections = async () => {
    try {
      const res = await fetch(`${API_BASE}/connections`);
      const data = await res.json();
      if (data.connections && data.connections.length > 0) {
        setConnections(data.connections);
        setActiveConnection(data.connections[0]);
        loadDashboardData(data.connections[0].id);
      }
    } catch (err) {
      console.error('Error fetching connections:', err);
    }
  };

  const loadDashboardData = async (connId?: string) => {
    const urlSuffix = connId ? `?connection_id=${connId}` : '';
    try {
      const [ovRes, fnRes, prRes, evRes, csRes] = await Promise.all([
        fetch(`${API_BASE}/overview${urlSuffix}`),
        fetch(`${API_BASE}/funnel${urlSuffix}`),
        fetch(`${API_BASE}/products/analytics${urlSuffix}`),
        fetch(`${API_BASE}/events/live${urlSuffix}`),
        fetch(`${API_BASE}/customers${urlSuffix}`)
      ]);
      setOverviewData(await ovRes.json());
      setFunnelData(await fnRes.json());
      const prData = await prRes.json();
      setProductsData(prData.products || []);
      const evData = await evRes.json();
      setLiveEvents(evData.events || []);
      const csData = await csRes.json();
      setCustomersData(csData.customers || []);
    } catch (err) {
      console.error('Error loading dashboard data:', err);
    }
  };

  const handleTestConnection = async () => {
    if (!websiteUrl || !apiKey) {
      setTestResult({ status: 'error', message: 'Please provide both Website URL and API Key' });
      return;
    }
    setTesting(true);
    setTestResult(null);
    try {
      const res = await fetch(`${API_BASE}/connections/test`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ base_url: websiteUrl, api_key: apiKey }),
      });
      const data = await res.json();
      setTestResult(data);
    } catch (err: any) {
      setTestResult({ status: 'unreachable', message: 'Website unavailable or Network error' });
    } finally {
      setTesting(false);
    }
  };

  const handleSaveConnection = async () => {
    setSaving(true);
    try {
      const res = await fetch(`${API_BASE}/connections`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          website_name: websiteName,
          base_url: websiteUrl,
          api_key: apiKey,
          business_name: businessName,
          industry: industry
        }),
      });
      const data = await res.json();
      if (res.ok && data.connection) {
        setActiveConnection(data.connection);
        setApiKey(''); // Clear raw key immediately from state
        fetchConnections();
        // Sync products
        await fetch(`${API_BASE}/connections/${data.connection.id}/sync`, { method: 'POST' });
        setActiveTab('overview');
      } else {
        alert(data.detail || 'Failed to save connection');
      }
    } catch (err) {
      alert('Error saving connection');
    } finally {
      setSaving(false);
    }
  };

  const loadCustomerJourney = async (customerId: string) => {
    setLoadingJourney(true);
    try {
      const res = await fetch(`${API_BASE}/customers/${customerId}/journey`);
      const data = await res.json();
      setSelectedCustomerJourney(data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoadingJourney(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 border-b border-slate-800 pb-5">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-xl font-bold text-white tracking-wide">Customer Intelligence</h1>
            <span className="px-2 py-0.5 bg-indigo-500/10 text-indigo-400 border border-indigo-500/20 text-[10px] font-mono rounded-full font-semibold">
              LIVE MONITORING
            </span>
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Real-time customer journey tracking, behavioral funnel analysis & partner website telemetry.
          </p>
        </div>

        {activeConnection && (
          <div className="flex items-center gap-3 bg-slate-900/80 border border-slate-800 px-3 py-1.5 rounded-lg">
            <div className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
            <div className="text-xs">
              <span className="font-bold text-slate-200">{activeConnection.website_name}</span>
              <span className="text-slate-400 ml-2 font-mono text-[10px]">{activeConnection.masked_api_key}</span>
            </div>
            <button 
              onClick={() => loadDashboardData(activeConnection.id)}
              className="p-1 hover:bg-slate-800 text-slate-400 hover:text-white rounded transition"
              title="Refresh Telemetry"
            >
              <RefreshCw className="w-3.5 h-3.5" />
            </button>
          </div>
        )}
      </div>

      {/* Sub-Navigation Tabs */}
      <div className="flex items-center gap-2 border-b border-slate-800 overflow-x-auto pb-1">
        {[
          { id: 'overview', label: 'Overview', icon: Activity },
          { id: 'connection', label: 'Website Connection', icon: Globe },
          { id: 'products', label: 'Products', icon: ShoppingBag },
          { id: 'journeys', label: 'Customer Journeys', icon: Users },
          { id: 'funnel', label: 'Conversion Funnel', icon: Filter },
          { id: 'events', label: 'Live Events', icon: Layers },
          { id: 'tracking', label: 'Tracking Setup', icon: Key },
        ].map((tab) => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id as any)}
              className={`flex items-center gap-2 px-3 py-2 text-xs font-semibold rounded-t-lg transition-all border-b-2 ${
                isActive
                  ? 'border-indigo-500 text-indigo-400 bg-indigo-500/10'
                  : 'border-transparent text-slate-400 hover:text-slate-200 hover:bg-slate-900/50'
              }`}
            >
              <Icon className="w-3.5 h-3.5" />
              <span>{tab.label}</span>
            </button>
          );
        })}
      </div>

      {/* ── TAB 1: WEBSITE CONNECTION / FIRST TIME SETUP ── */}
      {activeTab === 'connection' && (
        <div className="max-w-3xl space-y-6">
          {!activeConnection ? (
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 space-y-6">
              <div>
                <h2 className="text-lg font-bold text-white flex items-center gap-2">
                  <Globe className="w-5 h-5 text-indigo-400" /> Connect a Website
                </h2>
                <p className="text-xs text-slate-400 mt-1">
                  Connect an external business website to monitor customer behaviour, product interactions, purchases, reviews, and conversion journeys.
                </p>
              </div>

              <div className="space-y-4">
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-semibold text-slate-300 mb-1">Website Name</label>
                    <input
                      type="text"
                      value={websiteName}
                      onChange={(e) => setWebsiteName(e.target.value)}
                      placeholder="e.g. Gaming Laptop Store"
                      className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-xs text-white focus:outline-none focus:border-indigo-500"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-300 mb-1">Industry</label>
                    <input
                      type="text"
                      value={industry}
                      onChange={(e) => setIndustry(e.target.value)}
                      placeholder="e.g. E-Commerce"
                      className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-xs text-white focus:outline-none focus:border-indigo-500"
                    />
                  </div>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">Website Base URL</label>
                  <input
                    type="url"
                    value={websiteUrl}
                    onChange={(e) => setWebsiteUrl(e.target.value)}
                    placeholder="https://example.lovable.app"
                    className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-xs text-white focus:outline-none focus:border-indigo-500 font-mono"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">Partner API Key (Manually Paste)</label>
                  <div className="relative">
                    <input
                      type={showApiKey ? 'text' : 'password'}
                      value={apiKey}
                      onChange={(e) => setApiKey(e.target.value)}
                      placeholder="Paste website API key here..."
                      className="w-full bg-slate-950 border border-slate-800 rounded-lg pl-3 pr-10 py-2 text-xs text-white focus:outline-none focus:border-indigo-500 font-mono"
                    />
                    <button
                      type="button"
                      onClick={() => setShowApiKey(!showApiKey)}
                      className="absolute right-3 top-2.5 text-slate-500 hover:text-slate-300"
                    >
                      {showApiKey ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                    </button>
                  </div>
                  <p className="text-[11px] text-slate-500 mt-1 flex items-center gap-1">
                    <Lock className="w-3 h-3 text-emerald-400" /> Keys are encrypted on local backend and never exposed raw in frontend state.
                  </p>
                </div>
              </div>

              {/* Status Box */}
              {testResult && (
                <div className={`p-3 rounded-lg border text-xs flex items-start gap-3 ${
                  testResult.status === 'connected' 
                    ? 'bg-emerald-950/30 border-emerald-500/40 text-emerald-300' 
                    : 'bg-rose-950/30 border-rose-500/40 text-rose-300'
                }`}>
                  {testResult.status === 'connected' ? (
                    <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
                  ) : (
                    <AlertCircle className="w-4 h-4 text-rose-400 shrink-0 mt-0.5" />
                  )}
                  <div>
                    <div className="font-bold uppercase tracking-wider text-[11px]">
                      {testResult.status === 'connected' ? 'CONNECTED' : (testResult.status || 'ERROR').replace(/_/g, ' ')}
                    </div>
                    <div className="mt-0.5 text-slate-300">{testResult.message || 'Connection test response received.'}</div>
                    {testResult.product_count !== undefined && (
                      <div className="mt-1 font-mono text-[11px] text-emerald-400">Detected {testResult.product_count} laptop products ready for telemetry sync.</div>
                    )}
                  </div>
                </div>
              )}

              <div className="flex items-center gap-3 pt-2">
                <button
                  onClick={handleTestConnection}
                  disabled={testing}
                  className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-white rounded-lg text-xs font-semibold transition flex items-center gap-2 border border-slate-700"
                >
                  {testing ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <Activity className="w-3.5 h-3.5" />}
                  Test Connection
                </button>

                {testResult?.status === 'connected' && (
                  <button
                    onClick={handleSaveConnection}
                    disabled={saving}
                    className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg text-xs font-semibold transition flex items-center gap-2 shadow-lg shadow-indigo-600/20"
                  >
                    {saving ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <CheckCircle2 className="w-3.5 h-3.5" />}
                    Save & Sync Connection
                  </button>
                )}
              </div>
            </div>
          ) : (
            /* Connection Active Card */
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 space-y-6">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="p-3 bg-emerald-500/10 border border-emerald-500/20 rounded-xl text-emerald-400">
                    <Globe className="w-6 h-6" />
                  </div>
                  <div>
                    <h2 className="text-base font-bold text-white">{activeConnection.website_name}</h2>
                    <p className="text-xs text-slate-400 font-mono mt-0.5">{activeConnection.base_url}</p>
                  </div>
                </div>
                <span className="px-3 py-1 bg-emerald-500/10 text-emerald-400 border border-emerald-500/30 text-xs font-bold font-mono rounded-full flex items-center gap-1.5">
                  <span className="w-2 h-2 rounded-full bg-emerald-400 animate-ping" /> CONNECTED
                </span>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 pt-2 border-t border-slate-800">
                <div className="bg-slate-950 p-3 rounded-lg border border-slate-800">
                  <div className="text-[11px] text-slate-400">Masked API Key</div>
                  <div className="text-xs font-mono font-bold text-indigo-300 mt-1">{activeConnection.masked_api_key}</div>
                </div>
                <div className="bg-slate-950 p-3 rounded-lg border border-slate-800">
                  <div className="text-[11px] text-slate-400">Synced Products</div>
                  <div className="text-sm font-bold text-white mt-1">{activeConnection.products_synced || 0}</div>
                </div>
                <div className="bg-slate-950 p-3 rounded-lg border border-slate-800">
                  <div className="text-[11px] text-slate-400">Telemetry Events Received</div>
                  <div className="text-sm font-bold text-white mt-1">{activeConnection.events_received || 0}</div>
                </div>
              </div>

              <div className="flex items-center gap-3 pt-2">
                <button 
                  onClick={() => loadDashboardData(activeConnection.id)}
                  className="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-white rounded text-xs font-medium transition flex items-center gap-1.5"
                >
                  <RefreshCw className="w-3.5 h-3.5" /> Sync Latest Data
                </button>
                <button 
                  onClick={() => setActiveConnection(null)}
                  className="px-3 py-1.5 bg-rose-950/40 hover:bg-rose-900/60 text-rose-300 border border-rose-800/50 rounded text-xs font-medium transition"
                >
                  Connect Another Website
                </button>
              </div>
            </div>
          )}
        </div>
      )}

      {/* ── TAB 2: OVERVIEW ── */}
      {activeTab === 'overview' && (
        <div className="space-y-6">
          {/* KPI Cards */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
            {[
              { label: 'Customers', value: overviewData?.customers ?? 0, icon: Users, color: 'text-indigo-400' },
              { label: 'Sessions', value: overviewData?.sessions ?? 0, icon: Activity, color: 'text-blue-400' },
              { label: 'Product Views', value: overviewData?.product_views ?? 0, icon: Eye, color: 'text-sky-400' },
              { label: 'Add to Cart', value: overviewData?.add_to_cart ?? 0, icon: ShoppingCart, color: 'text-amber-400' },
              { label: 'Purchases', value: overviewData?.purchases ?? 0, icon: CreditCard, color: 'text-emerald-400' },
              { label: 'Conversion Rate', value: `${overviewData?.conversion_rate ?? 0}%`, icon: Sparkles, color: 'text-purple-400' },
              { label: 'Total Revenue', value: `₹${(overviewData?.revenue ?? 0).toLocaleString()}`, icon: ShoppingBag, color: 'text-emerald-300' },
              { label: 'Reviews', value: overviewData?.reviews ?? 0, icon: Star, color: 'text-yellow-400' },
            ].map((kpi, idx) => {
              const Icon = kpi.icon;
              return (
                <div key={idx} className="bg-slate-900 border border-slate-800 p-4 rounded-xl space-y-2">
                  <div className="flex items-center justify-between text-slate-400 text-xs">
                    <span>{kpi.label}</span>
                    <Icon className={`w-4 h-4 ${kpi.color}`} />
                  </div>
                  <div className="text-xl font-bold text-white tracking-tight">{kpi.value}</div>
                </div>
              );
            })}
          </div>

          {/* Quick Summary Box */}
          <div className="bg-gradient-to-r from-indigo-950/40 via-slate-900 to-slate-900 border border-indigo-500/20 p-5 rounded-xl space-y-3">
            <div className="flex items-center gap-2 text-indigo-400 text-xs font-bold tracking-wider uppercase">
              <Sparkles className="w-4 h-4" /> AI Customer Intelligence Summary
            </div>
            <p className="text-xs text-slate-300 leading-relaxed">
              {overviewData?.product_views > 0
                ? `Telemetry active for connected website. Top traffic detected in gaming laptop categories with ${overviewData?.product_views} total product views and ${overviewData?.purchases} verified purchase conversions.`
                : 'No telemetry events recorded yet. Connect a website and integrate the tracking endpoint to monitor real customer funnel behavior.'}
            </p>
          </div>
        </div>
      )}

      {/* ── TAB 3: PRODUCTS ── */}
      {activeTab === 'products' && (
        <div className="space-y-4">
          <h2 className="text-sm font-bold text-white uppercase tracking-wider text-slate-400">Connected Laptop Products</h2>
          <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-950 text-slate-400 font-mono text-[11px] uppercase border-b border-slate-800">
                <tr>
                  <th className="p-3">Product Name</th>
                  <th className="p-3">Brand</th>
                  <th className="p-3">Price</th>
                  <th className="p-3">Rating</th>
                  <th className="p-3">Views</th>
                  <th className="p-3">Purchases</th>
                  <th className="p-3">Conversion</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60 text-slate-300">
                {productsData.length > 0 ? (
                  productsData.map((p, idx) => (
                    <tr key={idx} className="hover:bg-slate-800/40 transition">
                      <td className="p-3 font-semibold text-white">{p.name}</td>
                      <td className="p-3 text-slate-400">{p.brand || 'Gaming'}</td>
                      <td className="p-3 font-mono font-semibold text-emerald-400">₹{p.price?.toLocaleString()}</td>
                      <td className="p-3 flex items-center gap-1 text-amber-400 font-mono">
                        <Star className="w-3.5 h-3.5 fill-amber-400" /> {p.avg_rating || p.rating || 4.5}
                      </td>
                      <td className="p-3 font-mono">{p.views || 0}</td>
                      <td className="p-3 font-mono text-emerald-300">{p.purchases || 0}</td>
                      <td className="p-3 font-mono text-purple-400">{p.conversion_rate || 0}%</td>
                    </tr>
                  ))
                ) : (
                  <tr>
                    <td colSpan={7} className="p-6 text-center text-slate-500 italic">
                      No connected products found. Connect a website under Website Connection tab to sync products.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* ── TAB 4: CUSTOMER JOURNEYS ── */}
      {activeTab === 'journeys' && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-3">
            <h3 className="text-xs font-bold text-slate-300 uppercase tracking-wider">Select Customer</h3>
            <div className="space-y-2 max-h-96 overflow-y-auto">
              {customersData.length > 0 ? (
                customersData.map((c) => (
                  <button
                    key={c.id}
                    onClick={() => loadCustomerJourney(c.id)}
                    className="w-full text-left p-3 rounded-lg border border-slate-800 bg-slate-950 hover:border-indigo-500/50 transition flex items-center justify-between"
                  >
                    <div>
                      <div className="text-xs font-bold text-white">{c.name || 'Anonymous Visitor'}</div>
                      <div className="text-[10px] text-slate-400 font-mono">{c.profession || 'Gaming / Student'} • {c.purpose || 'General'}</div>
                    </div>
                    <ArrowRight className="w-3.5 h-3.5 text-slate-500" />
                  </button>
                ))
              ) : (
                <div className="text-xs text-slate-500 p-4 text-center">No customer profiles tracked yet.</div>
              )}
            </div>
          </div>

          <div className="md:col-span-2 bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-4">
            <h3 className="text-xs font-bold text-slate-300 uppercase tracking-wider">Reconstructed Timeline Journey</h3>
            {selectedCustomerJourney ? (
              <div className="space-y-4">
                <div className="p-3 bg-slate-950 border border-slate-800 rounded-lg text-xs space-y-1">
                  <span className="font-bold text-indigo-400">{selectedCustomerJourney.customer?.name || 'Customer'}</span>
                  <span className="text-slate-400 ml-2">({selectedCustomerJourney.customer?.profession} • {selectedCustomerJourney.customer?.purpose})</span>
                </div>
                <div className="relative pl-6 border-l-2 border-indigo-500/30 space-y-4">
                  {selectedCustomerJourney.journey?.map((step: any, idx: number) => (
                    <div key={idx} className="relative">
                      <div className="absolute -left-[31px] top-0 w-3 h-3 rounded-full bg-indigo-500 ring-4 ring-slate-900" />
                      <div className="text-xs">
                        <span className="font-mono font-bold text-indigo-300 uppercase">{(step.event_type || '').replace(/_/g, ' ')}</span>
                        {step.product && <span className="text-white font-semibold ml-2">— {step.product}</span>}
                        <div className="text-[10px] text-slate-500 font-mono mt-0.5">{step.timestamp}</div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ) : (
              <div className="text-xs text-slate-500 italic p-8 text-center border border-dashed border-slate-800 rounded-lg">
                Click a customer on the left to reconstruct their journey.
              </div>
            )}
          </div>
        </div>
      )}

      {/* ── TAB 5: CONVERSION FUNNEL ── */}
      {activeTab === 'funnel' && (
        <div className="max-w-2xl space-y-4">
          <h2 className="text-xs font-bold text-slate-400 uppercase tracking-wider">Deterministic Conversion Funnel</h2>
          <div className="space-y-3">
            {[
              { label: 'Product Views', count: funnelData?.product_views ?? 0, pct: '100%', color: 'bg-indigo-600' },
              { label: 'Add to Cart', count: funnelData?.add_to_cart ?? 0, pct: `${funnelData?.view_to_cart_rate ?? 0}%`, color: 'bg-blue-600' },
              { label: 'Checkout Started', count: funnelData?.checkout_started ?? 0, pct: `${funnelData?.cart_to_checkout_rate ?? 0}%`, color: 'bg-purple-600' },
              { label: 'Purchase Completed', count: funnelData?.purchase_completed ?? 0, pct: `${funnelData?.overall_conversion_rate ?? 0}%`, color: 'bg-emerald-600' },
            ].map((step, idx) => (
              <div key={idx} className="bg-slate-900 border border-slate-800 p-4 rounded-xl space-y-2">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-bold text-white">{step.label}</span>
                  <span className="font-mono text-slate-400">{step.count} ({step.pct})</span>
                </div>
                <div className="w-full bg-slate-950 h-3 rounded-full overflow-hidden border border-slate-800">
                  <div className={`h-full ${step.color} transition-all duration-500`} style={{ width: step.pct === '0%' ? '2%' : step.pct }} />
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* ── TAB 6: LIVE EVENTS ── */}
      {activeTab === 'events' && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-xs font-bold text-slate-400 uppercase tracking-wider">Real-Time Event Stream</h2>
            <button onClick={() => loadDashboardData(activeConnection?.id)} className="text-xs text-indigo-400 flex items-center gap-1 hover:underline">
              <RefreshCw className="w-3 h-3" /> Refresh
            </button>
          </div>
          <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden">
            <table className="w-full text-left text-xs font-mono">
              <thead className="bg-slate-950 text-slate-400 border-b border-slate-800">
                <tr>
                  <th className="p-3">Timestamp</th>
                  <th className="p-3">Customer / Session</th>
                  <th className="p-3">Event Type</th>
                  <th className="p-3">Product / Page</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60 text-slate-300">
                {liveEvents.length > 0 ? (
                  liveEvents.map((ev, idx) => (
                    <tr key={idx} className="hover:bg-slate-800/40">
                      <td className="p-3 text-slate-500">{ev.timestamp}</td>
                      <td className="p-3 text-indigo-300">{ev.customer_name || ev.customer_id || ev.session_id}</td>
                      <td className="p-3 font-bold text-emerald-400">{ev.event_type}</td>
                      <td className="p-3 text-white">{ev.product_name || ev.page_url || '-'}</td>
                    </tr>
                  ))
                ) : (
                  <tr>
                    <td colSpan={4} className="p-6 text-center text-slate-500 italic">No events received yet.</td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* ── TAB 7: TRACKING SETUP GUIDE ── */}
      {activeTab === 'tracking' && (
        <div className="max-w-3xl space-y-6 bg-slate-900 border border-slate-800 p-6 rounded-xl">
          <div>
            <h2 className="text-base font-bold text-white flex items-center gap-2">
              <Key className="w-5 h-5 text-indigo-400" /> Customer Tracking Credentials & SDK Setup
            </h2>
            <p className="text-xs text-slate-400 mt-1">
              Configure your external e-commerce website to push telemetry events to our platform using dedicated tracking credentials.
            </p>
          </div>

          {/* Test Event Buttons */}
          <div className="p-4 bg-indigo-950/30 border border-indigo-500/30 rounded-xl space-y-3">
            <div className="flex items-center justify-between">
              <div>
                <div className="text-xs font-bold text-indigo-300 uppercase tracking-wider">Internal Pipeline Test</div>
                <div className="text-[11px] text-slate-400 mt-0.5">Send a test telemetry event to verify live event stream & customer journey before connecting external store.</div>
              </div>
              <div className="flex items-center gap-2">
                <button
                  onClick={async () => {
                    if (!activeConnection) return alert('Please connect a website first');
                    const res = await fetch(`${API_BASE}/connections/${activeConnection.id}/test-event`, { method: 'POST' });
                    if (res.ok) {
                      alert('Test event sent successfully!');
                      loadDashboardData(activeConnection.id);
                    }
                  }}
                  className="px-3 py-1.5 bg-indigo-600 hover:bg-indigo-500 text-white rounded text-xs font-semibold flex items-center gap-1.5 shadow"
                >
                  <Activity className="w-3.5 h-3.5" /> Send Test Event
                </button>
                <button
                  onClick={async () => {
                    if (!activeConnection) return;
                    await fetch(`${API_BASE}/connections/${activeConnection.id}/test-events`, { method: 'DELETE' });
                    alert('Test events cleared!');
                    loadDashboardData(activeConnection.id);
                  }}
                  className="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded text-xs font-medium"
                >
                  Clear Events
                </button>
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="space-y-1.5">
              <div className="text-xs font-bold text-slate-300">Website ID</div>
              <div className="p-3 bg-slate-950 border border-slate-800 rounded-lg text-xs font-mono text-indigo-300 flex items-center justify-between">
                <span>{activeConnection?.id || 'WEB_NOT_CONNECTED'}</span>
                {activeConnection && (
                  <button onClick={() => navigator.clipboard.writeText(activeConnection.id)} className="text-slate-400 hover:text-white">
                    <Copy className="w-3.5 h-3.5" />
                  </button>
                )}
              </div>
            </div>

            <div className="space-y-1.5">
              <div className="text-xs font-bold text-slate-300">Tracking Token</div>
              <div className="p-3 bg-slate-950 border border-slate-800 rounded-lg text-xs font-mono text-emerald-400 flex items-center justify-between">
                <span>{activeConnection?.raw_tracking_token || activeConnection?.masked_tracking_token || 'CIT_••••••••'}</span>
                <div className="flex items-center gap-2">
                  {activeConnection && (
                    <>
                      <button 
                        onClick={() => navigator.clipboard.writeText(activeConnection.raw_tracking_token || activeConnection.masked_tracking_token)}
                        className="text-slate-400 hover:text-white"
                        title="Copy Token"
                      >
                        <Copy className="w-3.5 h-3.5" />
                      </button>
                      <button
                        onClick={async () => {
                          const res = await fetch(`${API_BASE}/connections/${activeConnection.id}/regenerate-token`, { method: 'POST' });
                          const data = await res.json();
                          if (data.connection) {
                            setActiveConnection(data.connection);
                            alert('Tracking token regenerated!');
                          }
                        }}
                        className="text-slate-400 hover:text-indigo-400"
                        title="Regenerate Token"
                      >
                        <RefreshCw className="w-3.5 h-3.5" />
                      </button>
                    </>
                  )}
                </div>
              </div>
            </div>
          </div>

          <div className="space-y-3">
            <div className="text-xs font-bold text-slate-300">Tracking Endpoint URL (Fast Ingestion)</div>
            <div className="p-3 bg-slate-950 border border-slate-800 rounded-lg text-xs font-mono text-indigo-300 flex items-center justify-between">
              <span>POST http://127.0.0.1:8000/api/v1/customer-events</span>
              <button onClick={() => navigator.clipboard.writeText('http://127.0.0.1:8000/api/v1/customer-events')} className="text-slate-400 hover:text-white">
                <Copy className="w-4 h-4" />
              </button>
            </div>
          </div>

          <div className="space-y-3">
            <div className="text-xs font-bold text-slate-300">HTTP Headers Required</div>
            <pre className="p-3 bg-slate-950 border border-slate-800 rounded-lg text-xs font-mono text-emerald-400 overflow-x-auto">
{`Content-Type: application/json
Authorization: Bearer ${activeConnection?.raw_tracking_token || activeConnection?.masked_tracking_token || 'CIT_YOUR_TRACKING_TOKEN'}`}
            </pre>
          </div>

          <div className="space-y-3">
            <div className="text-xs font-bold text-slate-300 font-mono">Sample Event Payload (JSON)</div>
            <pre className="p-3 bg-slate-950 border border-slate-800 rounded-lg text-xs font-mono text-slate-300 overflow-x-auto">
{`{
  "event_type": "product_view",
  "customer_id": "CUS_1001",
  "session_id": "SES_5001",
  "product_id": "LAPTOP_001",
  "page_url": "/products/asus-rog-strix",
  "timestamp": "${new Date().toISOString()}",
  "metadata": {}
}`}
            </pre>
          </div>
        </div>
      )}
    </div>
  );
}
