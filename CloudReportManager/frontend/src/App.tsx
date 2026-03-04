import React, { useState, useEffect, useCallback } from 'react';
import axios from 'axios';
import {
    Chart as ChartJS,
    CategoryScale,
    LinearScale,
    PointElement,
    LineElement,
    Title,
    Tooltip,
    Legend,
} from 'chart.js';
import { Line } from 'react-chartjs-2';
import { Download, LogOut, RefreshCcw, AlertCircle, Loader2 } from 'lucide-react';

ChartJS.register(
    CategoryScale,
    LinearScale,
    PointElement,
    LineElement,
    Title,
    Tooltip,
    Legend
);

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api";

interface Measurement {
    id: string;
    ts: string;
    source: string;
    temperature: number | null;
    pressure: number | null;
    energy: number | null;
    material: number | null;
    cycle_time: number | null;
    payload: any;
}

const App: React.FC = () => {
    const [isLoggedIn, setIsLoggedIn] = useState(false);
    const [username, setUsername] = useState("");
    const [password, setPassword] = useState("");
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState<string | null>(null);

    // Filters
    const [source, setSource] = useState("");
    const [start, setStart] = useState(new Date(Date.now() - 24 * 60 * 60 * 1000).toISOString().slice(0, 16));
    const [end, setEnd] = useState(new Date().toISOString().slice(0, 16));

    // Data & Pagination
    const [data, setData] = useState<Measurement[]>([]);
    const [total, setTotal] = useState(0);
    const [offset, setOffset] = useState(0);
    const limit = 50;

    const handleLogin = async (e: React.FormEvent) => {
        e.preventDefault();
        setLoading(true);
        setError(null);
        try {
            const resp = await axios.post(`${API_BASE}/login`, { username, password });
            if (resp.data.access === "granted") {
                setIsLoggedIn(true);
            }
        } catch (err) {
            setError("Invalid username or password");
        } finally {
            setLoading(false);
        }
    };

    const fetchData = useCallback(async () => {
        setLoading(true);
        setError(null);
        try {
            const resp = await axios.get(`${API_BASE}/query`, {
                params: {
                    source: source || undefined,
                    start: new Date(start).toISOString(),
                    end: new Date(end).toISOString(),
                    limit,
                    offset
                }
            });
            setData(resp.data.items);
            setTotal(resp.data.total);
        } catch (err) {
            setError("Failed to fetch data from the server");
        } finally {
            setLoading(false);
        }
    }, [source, start, end, offset]);

    useEffect(() => {
        if (isLoggedIn) {
            fetchData();
        }
    }, [isLoggedIn, fetchData]);

    const handleExport = (format: 'csv' | 'txt') => {
        const params = new URLSearchParams({
            format,
            start: new Date(start).toISOString(),
            end: new Date(end).toISOString(),
        });
        if (source) params.append('source', source);

        window.open(`${API_BASE}/export?${params.toString()}`, '_blank');
    };

    const getChartData = (label: string, field: keyof Measurement, color: string) => ({
        labels: data.map(d => new Date(d.ts).toLocaleTimeString()),
        datasets: [{
            label,
            data: data.map(d => d[field] as number),
            borderColor: color,
            backgroundColor: color + '33',
            fill: true,
            tension: 0.3,
        }]
    });

    if (!isLoggedIn) {
        return (
            <div className="login-container">
                <div className="card" style={{ width: '350px' }}>
                    <div style={{ textAlign: 'center', marginBottom: '2rem' }}>
                        <h2 style={{ margin: 0, color: 'var(--primary)' }}>Compax</h2>
                        <p style={{ color: 'var(--text-muted)', fontSize: '0.9rem' }}>Cloud Report Manager</p>
                    </div>
                    {error && <div style={{ color: '#ef4444', marginBottom: '1rem', fontSize: '0.875rem', display: 'flex', gap: '5px' }}><AlertCircle size={16} /> {error}</div>}
                    <form onSubmit={handleLogin}>
                        <label className="label">Username</label>
                        <input className="input" value={username} onChange={e => setUsername(e.target.value)} required />
                        <label className="label">Password</label>
                        <input className="input" type="password" value={password} onChange={e => setPassword(e.target.value)} required />
                        <button className="btn" style={{ width: '100%' }} disabled={loading}>
                            {loading ? 'Logging in...' : 'Sign In'}
                        </button>
                    </form>
                </div>
            </div>
        );
    }

    return (
        <div>
            <nav className="nav">
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                    <div style={{ width: '32px', height: '32px', background: 'var(--primary)', borderRadius: '6px' }}></div>
                    <h2 style={{ margin: 0, fontSize: '1.25rem' }}>CloudReportManager</h2>
                </div>
                <button onClick={() => setIsLoggedIn(false)} className="btn" style={{ background: 'transparent', color: '#f87171', border: '1px solid #f87171', display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <LogOut size={16} /> Logout
                </button>
            </nav>

            <div className="dashboard">
                <div className="card" style={{ display: 'flex', gap: '1.5rem', flexWrap: 'wrap', alignItems: 'flex-end', marginBottom: '1.5rem' }}>
                    <div style={{ flex: 1, minWidth: '200px' }}>
                        <label className="label">Source Device</label>
                        <select className="input" style={{ marginBottom: 0 }} value={source} onChange={e => { setSource(e.target.value); setOffset(0); }}>
                            <option value="">All Sources</option>
                            <option value="PLC1">PLC-01</option>
                            <option value="PLC2">PLC-02</option>
                            <option value="PLC3">PLC-03</option>
                        </select>
                    </div>
                    <div style={{ flex: 1, minWidth: '200px' }}>
                        <label className="label">Start Time</label>
                        <input type="datetime-local" className="input" style={{ marginBottom: 0 }} value={start} onChange={e => { setStart(e.target.value); setOffset(0); }} />
                    </div>
                    <div style={{ flex: 1, minWidth: '200px' }}>
                        <label className="label">End Time</label>
                        <input type="datetime-local" className="input" style={{ marginBottom: 0 }} value={end} onChange={e => { setEnd(e.target.value); setOffset(0); }} />
                    </div>
                    <div style={{ display: 'flex', gap: '0.75rem' }}>
                        <button onClick={fetchData} className="btn" style={{ display: 'flex', alignItems: 'center', gap: '8px' }} disabled={loading}>
                            {loading ? <Loader2 size={16} className="animate-spin" /> : <RefreshCcw size={16} />} Refresh
                        </button>
                        <button onClick={() => handleExport('csv')} className="btn" style={{ background: '#10b981', display: 'flex', alignItems: 'center', gap: '8px' }}>
                            <Download size={16} /> CSV
                        </button>
                        <button onClick={() => handleExport('txt')} className="btn" style={{ background: '#6366f1', display: 'flex', alignItems: 'center', gap: '8px' }}>
                            <Download size={16} /> TXT
                        </button>
                    </div>
                </div>

                {error && <div className="card" style={{ background: '#fef2f2', border: '1px solid #f87171', color: '#991b1b', marginBottom: '1.5rem' }}>{error}</div>}

                <div className="grid">
                    <div className="chart-box">
                        <h4 style={{ margin: '0 0 1rem 0', color: 'var(--text-muted)' }}>Temperature Trend (°C)</h4>
                        <div style={{ height: 'calc(100% - 30px)' }}>
                            <Line data={getChartData('Temp', 'temperature', '#3b82f6')} options={{ responsive: true, maintainAspectRatio: false }} />
                        </div>
                    </div>
                    <div className="chart-box">
                        <h4 style={{ margin: '0 0 1rem 0', color: 'var(--text-muted)' }}>Pressure Trend (Bar)</h4>
                        <div style={{ height: 'calc(100% - 30px)' }}>
                            <Line data={getChartData('Press', 'pressure', '#10b981')} options={{ responsive: true, maintainAspectRatio: false }} />
                        </div>
                    </div>
                </div>

                <div className="card" style={{ marginTop: '1.5rem', padding: '0', overflow: 'hidden' }}>
                    <div style={{ padding: '1.5rem', borderBottom: '1px solid var(--border)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <h3 style={{ margin: 0 }}>Measurement Logs</h3>
                        <span style={{ fontSize: '0.875rem', color: 'var(--text-muted)' }}>Showing {data.length} of {total} records</span>
                    </div>
                    <div style={{ overflowX: 'auto' }}>
                        <table>
                            <thead>
                                <tr>
                                    <th>Time</th><th>Source</th><th>Temp</th><th>Press</th><th>Cycle</th><th>Energy</th>
                                </tr>
                            </thead>
                            <tbody>
                                {data.map(r => (
                                    <tr key={r.id}>
                                        <td>{new Date(r.ts).toLocaleString()}</td>
                                        <td><span style={{ background: '#3b82f622', color: '#3b82f6', padding: '2px 8px', borderRadius: '4px', fontSize: '0.75rem', fontWeight: 600 }}>{r.source}</span></td>
                                        <td>{r.temperature?.toFixed(1) || '-'}</td>
                                        <td>{r.pressure?.toFixed(1) || '-'}</td>
                                        <td>{r.cycle_time?.toFixed(2) || '-'}</td>
                                        <td>{r.energy?.toFixed(2) || '-'}</td>
                                    </tr>
                                ))}
                                {data.length === 0 && !loading && (
                                    <tr><td colSpan={6} style={{ textAlign: 'center', padding: '3rem', color: 'var(--text-muted)' }}>No records found for the selected range.</td></tr>
                                )}
                            </tbody>
                        </table>
                    </div>

                    <div style={{ padding: '1rem', borderTop: '1px solid var(--border)', display: 'flex', justifyContent: 'center', gap: '1rem' }}>
                        <button className="btn" disabled={offset === 0 || loading} onClick={() => setOffset(Math.max(0, offset - limit))}>Previous</button>
                        <button className="btn" disabled={offset + limit >= total || loading} onClick={() => setOffset(offset + limit)}>Next</button>
                    </div>
                </div>
            </div>
        </div>
    );
};

export default App;
