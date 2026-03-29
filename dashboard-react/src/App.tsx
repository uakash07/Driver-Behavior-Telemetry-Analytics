import { useEffect, useState, useMemo } from 'react';
import { 
  ShieldCheck, Target, AlertTriangle, TrendingUp, TrendingDown, 
  Cpu, Gauge, CheckCircle, Activity, Battery, TriangleAlert, MoveRight
} from 'lucide-react';
import { 
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip as RechartsTooltip, ResponsiveContainer, 
  BarChart, Bar, Cell, Scatter, ComposedChart, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, 
  Radar, PieChart, Pie
} from 'recharts';
import './App.css';

const API_URL = 'http://127.0.0.1:5001/api';

function App() {
  const [drivers, setDrivers] = useState<any[]>([]);
  const [selectedDriverId, setSelectedDriverId] = useState<number | 'all'>('all');
  const [featureImportance, setFeatureImportance] = useState<any[]>([]);
  const [modelMetrics, setModelMetrics] = useState<any>({});
  const [riskDistribution, setRiskDistribution] = useState<any>({});
  
  // Specific driver state
  const [driverTrips, setDriverTrips] = useState<any[]>([]);
  const [driverFeedback, setDriverFeedback] = useState<any>(null);
  const [driverSummary, setDriverSummary] = useState<any>(null);

  // Table State
  const [sortConfig, setSortConfig] = useState<{key: string, dir: 'asc'|'desc'}>({key: 'trip_id', dir: 'desc'});
  const [filterRisk, setFilterRisk] = useState<string>('all');

  // Load Gloabl Datasets
  useEffect(() => {
    Promise.all([
      fetch(`${API_URL}/drivers`).then(r => r.json()),
      fetch(`${API_URL}/model/feature-importance`).then(r => r.json()),
      fetch(`${API_URL}/model-performance`).then(r => r.json()),
      fetch(`${API_URL}/risk-distribution`).then(r => r.json()),
      fetch(`${API_URL}/all-trips`).then(r => r.json())
    ]).then(([d, f, m, rdist, t]) => {
      setDrivers(d);
      setFeatureImportance(f);
      setModelMetrics(m);
      setRiskDistribution(rdist);
      if (selectedDriverId === 'all') {
        const sorted = t.sort((a,b) => b.trip_id - a.trip_id);
        setDriverTrips(sorted.slice(0, 100)); // Limit memory map to 100 globally
      }
    });
  }, []);

  // Sync specific contexts
  useEffect(() => {
    if (selectedDriverId !== 'all') {
      Promise.all([
        fetch(`${API_URL}/driver/${selectedDriverId}/trips`).then(r => r.json()),
        fetch(`${API_URL}/driver/${selectedDriverId}/latest-feedback`).then(r => r.json()),
        fetch(`${API_URL}/driver/${selectedDriverId}/summary`).then(r => r.json())
      ]).then(([trips, feedback, summary]) => {
        setDriverTrips(trips);
        setDriverFeedback(feedback && feedback.trip_id ? feedback : null);
        setDriverSummary(summary);
      });
    } else {
      setDriverFeedback(null);
      setDriverSummary(null);
      fetch(`${API_URL}/all-trips`)
        .then(r => r.json())
        .then(t => {
          const sorted = t.sort((a,b) => b.trip_id - a.trip_id);
          setDriverTrips(sorted.slice(0, 100));
        });
    }
  }, [selectedDriverId]);

  // Derived Values
  const getTrendIcon = (slope: number) => {
    if (slope > 0.05) return <TrendingUp size={20} color="var(--accent-red)" />;
    if (slope < -0.05) return <TrendingDown size={20} color="var(--accent-green)" />;
    return <MoveRight size={20} color="var(--accent-yellow)" />;
  };

  const getSeverityColor = (sev: string) => {
    switch((sev || '').toLowerCase()) {
      case 'critical': return 'var(--accent-red)';
      case 'risky': case 'high': return 'var(--accent-red)';
      case 'moderate': case 'medium': return 'var(--accent-yellow)';
      case 'safe': case 'low': return 'var(--accent-green)';
      default: return 'var(--accent-blue)';
    }
  };

  const sortedTrips = useMemo(() => {
    let sortable = [...driverTrips];
    if (filterRisk !== 'all') {
      sortable = sortable.filter(t => (t.risk_category || '').toLowerCase() === filterRisk.toLowerCase());
    }
    sortable.sort((a, b) => {
      const aVal = a[sortConfig.key];
      const bVal = b[sortConfig.key];
      if (aVal < bVal) return sortConfig.dir === 'asc' ? -1 : 1;
      if (aVal > bVal) return sortConfig.dir === 'asc' ? 1 : -1;
      return 0;
    });
    return sortable;
  }, [driverTrips, sortConfig, filterRisk]);

  const requestSort = (key: string) => {
    let dir: 'asc'|'desc' = 'desc';
    if (sortConfig.key === key && sortConfig.dir === 'desc') {
      dir = 'asc';
    }
    setSortConfig({ key, dir });
  };

  // Helper formatting Radar Graph Data
  const driverRadarData = useMemo(() => {
    if (!driverTrips.length) return [];
    const avgScore = driverSummary?.avg_risk || 50;
    // Map bounds to 0-100 radar scores based inversely or directly
    return [
      { subject: 'Speed Control', A: 100 - (driverTrips.reduce((s,t) => s + t.overspeed_rate, 0)/driverTrips.length)*100, fullMark: 100 },
      { subject: 'Braking Precision', A: 100 - (driverTrips.reduce((s,t) => s + t.harsh_braking_rate, 0)/driverTrips.length)*100, fullMark: 100 },
      { subject: 'Smooth Accel', A: 100 - (driverTrips.reduce((s,t) => s + t.sudden_accel_rate, 0)/driverTrips.length)*100, fullMark: 100 },
      { subject: 'Consistency', A: 100 - avgScore, fullMark: 100 },
    ];
  }, [driverTrips, driverSummary]);

  // Behavior Pie Data
  const behaviorPieData = useMemo(() => {
    if (!driverTrips.length) return [];
    const counts = driverTrips.reduce((acc, t) => {
      acc[t.risk_category] = (acc[t.risk_category] || 0) + 1;
      return acc;
    }, {});
    const colors = {
      'Critical': 'var(--accent-red)',
      'Risky': 'var(--accent-red)',
      'High': 'var(--accent-red)',
      'Moderate': 'var(--accent-yellow)',
      'Medium': 'var(--accent-yellow)',
      'Safe': 'var(--accent-green)',
      'Low': 'var(--accent-green)'
    };
    return Object.keys(counts).map(k => ({ name: k, value: counts[k], fill: colors[k] || 'var(--accent-blue)' }));
  }, [driverTrips]);


  return (
    <div className="dashboard-container">
      {/* ── HEADER ── */}
      <header className="header">
        <div>
          <h1>Driver Risk Analytics</h1>
          <p style={{ color: 'var(--text-muted)', marginTop: '0.25rem', letterSpacing: '1px' }}>
            AI-Based Post-Drive Behavior Profiling & Risk Analysis System
          </p>
        </div>
        <div className="selector-wrapper">
          <Activity color="var(--accent-blue)" size={20} />
          <select 
            className="driver-select" 
            value={selectedDriverId} 
            onChange={(e) => setSelectedDriverId(e.target.value === 'all' ? 'all' : parseInt(e.target.value))}
          >
            <option value="all">GLOBAL FLEET OVERVIEW</option>
            {drivers.map(d => (
              <option key={d.driver_id} value={d.driver_id}>
                DRIVER ID {d.driver_id} — RISK {d.avg_risk_score}
              </option>
            ))}
          </select>
        </div>
      </header>

      {/* ── KPI OVERVIEW BOARD ── */}
      <div className="stats-grid">
        <div className="stat-card">
          <div className="stat-header"><span>{selectedDriverId === 'all' ? 'Monitored Fleet size' : 'Logged Trips'}</span><Target size={20} color="var(--accent-blue)" /></div>
          <h2 className="stat-value">{selectedDriverId === 'all' ? drivers.length : driverTrips.length}</h2>
        </div>
        <div className="stat-card">
          <div className="stat-header">
            <span>{selectedDriverId === 'all' ? 'Fleet Avg Risk' : 'Historical Avg Risk'}</span>
            <AlertTriangle size={20} color="var(--accent-yellow)" />
          </div>
          <h2 className="stat-value">
            {selectedDriverId === 'all' ? (drivers.length ? Math.round(drivers.reduce((acc, d) => acc + d.avg_risk_score, 0) / drivers.length) : 0) : driverSummary?.avg_risk || 0}
            {getTrendIcon(selectedDriverId === 'all' ? 0 : (driverSummary?.trend_slope || 0))}
          </h2>
        </div>
        <div className="stat-card" style={{ gridColumn: selectedDriverId === 'all' ? undefined : 'span 2' }}>
          <div className="stat-header"><span>{selectedDriverId === 'all' ? 'Volume Trip Capture' : 'AI Behavior Assessment'}</span><ShieldCheck size={20} color="var(--accent-green)" /></div>
          {selectedDriverId === 'all' ? (
             <h2 className="stat-value">3,490+</h2>
          ) : (
            <p style={{ fontSize: '1.25rem', fontWeight: 700, margin: 0, color: getSeverityColor(driverFeedback?.overall_severity), textTransform: 'uppercase' }}>
              {driverSummary?.behavior_class || "SCORING PENDING"}
            </p>
          )}
        </div>
      </div>

      {/* ── CORE CHARTS AREA ── */}
      {selectedDriverId === 'all' ? (
        
        // ================= GLOBAL VIEW =================
        <div className="grid-2col">
            <div className="panel">
              <h3 className="panel-title"><Target size={24}/> SHAP-Approximate Feature Importances</h3>
              <ResponsiveContainer width="100%" height={320}>
                 <BarChart data={featureImportance.slice(0, 6)} layout="vertical" margin={{ left: 40 }}>
                    <CartesianGrid strokeDasharray="3 3" horizontal={true} vertical={false} stroke="rgba(255,255,255,0.05)"/>
                    <XAxis type="number" hide />
                    <YAxis dataKey="feature" type="category" stroke="var(--text-muted)" tick={{fontSize: 12, fill: 'var(--text-muted)'}} width={120} />
                    <RechartsTooltip cursor={{fill: 'rgba(255,255,255,0.05)'}} />
                    <Bar dataKey="importance" radius={[0, 4, 4, 0]}>
                      {featureImportance.slice(0, 6).map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={index < 2 ? 'var(--accent-red)' : index < 4 ? 'var(--accent-yellow)' : 'var(--accent-blue)'} />
                      ))}
                    </Bar>
                 </BarChart>
               </ResponsiveContainer>
            </div>

            <div className="panel">
              <h3 className="panel-title"><Cpu size={24}/> AI Model Precision Pipelines</h3>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem', marginTop: '1rem' }}>
                {Object.entries(modelMetrics).map(([key, val]: any) => (
                  <div key={key} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <div style={{ textTransform: 'uppercase', fontWeight: 700, color: 'var(--text-muted)' }}>{key.replace('_', ' ')}</div>
                    <div style={{ display: 'flex', gap: '2rem' }}>
                      <div style={{textAlign: 'center'}}><div style={{fontSize: '0.75rem', color: '#888'}}>ACCURACY</div><div style={{fontSize: '1.5rem', fontWeight: 800, color: 'var(--accent-blue)'}}>{(val.accuracy * 100).toFixed(1)}%</div></div>
                      <div style={{textAlign: 'center'}}><div style={{fontSize: '0.75rem', color: '#888'}}>PRECISION</div><div style={{fontSize: '1.5rem', fontWeight: 800, color: 'var(--accent-purple)'}}>{(val.precision * 100).toFixed(1)}%</div></div>
                      <div style={{textAlign: 'center'}}><div style={{fontSize: '0.75rem', color: '#888'}}>RECALL</div><div style={{fontSize: '1.5rem', fontWeight: 800, color: 'var(--text-main)'}}>{(val.recall * 100).toFixed(1)}%</div></div>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="panel" style={{ gridColumn: 'span 2' }}>
              <h3 className="panel-title"><Activity size={24}/> Global Anomaly & Risk Distribution</h3>
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={Object.entries(riskDistribution).map(([k,v]) => ({name: k, value: v}))}>
                  <XAxis dataKey="name" stroke="var(--text-muted)" />
                  <YAxis stroke="var(--text-muted)" />
                  <RechartsTooltip cursor={{fill: 'rgba(255,255,255,0.05)'}} />
                  <Bar dataKey="value" radius={[4, 4, 0, 0]}>
                    {Object.entries(riskDistribution).map(([k]) => (
                      <Cell key={k} fill={getSeverityColor(k)} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
        </div>

      ) : (

        // ================= SPECIFIC DRIVER VIEW =================
        <>
          <div className="grid-3col">
            <div className="panel">
              <h3 className="panel-title"><Gauge size={20}/> Telemetry Radar</h3>
              <ResponsiveContainer width="100%" height={260}>
                <RadarChart outerRadius="80%" data={driverRadarData}>
                  <PolarGrid stroke="rgba(255,255,255,0.1)" />
                  <PolarAngleAxis dataKey="subject" tick={{ fill: 'var(--accent-blue)', fontSize: 11 }} />
                  <PolarRadiusAxis angle={30} domain={[0, 100]} tick={false} axisLine={false} />
                  <Radar name="Driver Profiling" dataKey="A" stroke="var(--accent-cyan)" fill="var(--accent-blue)" fillOpacity={0.6} />
                </RadarChart>
              </ResponsiveContainer>
            </div>

            <div className="panel">
              <h3 className="panel-title"><TrendingUp size={20}/> Trend Trajectory</h3>
              <ResponsiveContainer width="100%" height={260}>
                <PieChart>
                  <Pie data={behaviorPieData} dataKey="value" innerRadius={60} outerRadius={80} paddingAngle={5}>
                    {behaviorPieData.map((entry, index) => <Cell key={`cell-${index}`} fill={entry.fill} />)}
                  </Pie>
                  <RechartsTooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>

            <div className="panel" style={{ overflowY: 'auto' }}>
              <h3 className="panel-title"><Battery size={20}/> AI Coaching System</h3>
              {driverFeedback?.warnings?.length > 0 ? (
                <div className="feedback-container">
                  {driverFeedback.warnings.map((w: any, idx: number) => (
                    <div key={idx} className={`feedback-card ${w.severity}`}>
                      <div className="feedback-header">
                        <span className="feedback-title">
                          {w.severity === 'critical' || w.severity === 'high' ? <TriangleAlert size={18} color="var(--accent-red)"/> : <CheckCircle size={18} color="var(--accent-yellow)"/>}
                          {w.message}
                        </span>
                      </div>
                      <ul className="feedback-tips">
                        {w.tips.map((tip: string, i: number) => <li key={i}>{tip}</li>)}
                      </ul>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="feedback-card safe" style={{marginTop: 'auto', marginBottom: 'auto'}}>
                  <div className="feedback-header"><span className="feedback-title"><CheckCircle size={18} color="var(--accent-green)"/> Perfect Drive Record!</span></div>
                  <ul className="feedback-tips"><li>Excellent Telemetry. Mileage optimization achieved!</li></ul>
                </div>
              )}
            </div>
          </div>

          <div className="panel" style={{ marginBottom: '2rem' }}>
            <h3 className="panel-title"><Activity size={24}/> Sequential Risk Trajectory & Anomaly Masking</h3>
            <ResponsiveContainer width="100%" height={320}>
              <ComposedChart data={driverTrips} margin={{ top: 10, right: 30, left: 0, bottom: 0 }}>
                <defs>
                  <linearGradient id="colorRisk" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="var(--accent-red)" stopOpacity={0.4}/>
                    <stop offset="95%" stopColor="var(--accent-red)" stopOpacity={0}/>
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                <XAxis dataKey="trip_id" stroke="var(--text-muted)" />
                <YAxis stroke="var(--text-muted)" domain={[0, 100]} />
                <RechartsTooltip contentStyle={{ backgroundColor: 'var(--bg-dark)', borderColor: 'var(--border-color)', borderRadius: '8px' }}/>
                <Area type="monotone" dataKey="risk_score" stroke="var(--accent-red)" fillOpacity={1} fill="url(#colorRisk)" name="Risk Score" />
                {/* Isolation Forest Anomaly Detection Scatter Overlay! */}
                <Scatter name="Anomalies" data={driverTrips.filter(t => t.is_anomaly === -1)} fill="var(--accent-yellow)" shape="circle" strokeWidth={2}/>
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        </>
      )}

      {/* ── SORTABLE TRIP MATRIX LOGS ── */}
      <div className="panel">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <h3 className="panel-title">Trip Diagnostics Matrix</h3>
          <select style={{ backgroundColor: '#111', color: 'var(--text-main)', border: '1px solid var(--border-color)', padding: '0.25rem' }} value={filterRisk} onChange={(e) => setFilterRisk(e.target.value)}>
            <option value="all">Filter Risk: ALL</option>
            <option value="safe">SAFE</option>
            <option value="moderate">MODERATE</option>
            <option value="risky">RISKY</option>
            <option value="critical">CRITICAL</option>
          </select>
        </div>
        <div style={{ overflowX: 'auto', maxHeight: '500px' }}>
          <table className="data-table">
            <thead>
              <tr>
                <th onClick={() => requestSort('trip_id')}>Trip ID {sortConfig.key==='trip_id' && (sortConfig.dir==='asc'?'↑':'↓')}</th>
                {selectedDriverId === 'all' && <th>Driver</th>}
                <th onClick={() => requestSort('avg_speed')}>Speed (μ)</th>
                <th onClick={() => requestSort('sudden_accel_rate')}>Harsh Accel</th>
                <th onClick={() => requestSort('harsh_braking_rate')}>Harsh Brake</th>
                <th onClick={() => requestSort('risk_score')}>Risk Score {sortConfig.key==='risk_score' && (sortConfig.dir==='asc'?'↑':'↓')}</th>
                <th>Diagnostic</th>
                <th>Anomaly</th>
              </tr>
            </thead>
            <tbody>
              {sortedTrips.map((t, idx) => (
                <tr key={`${t.trip_id}-${idx}`} className={t.risk_score >= 80 ? 'table-row-critical' : t.risk_score <= 20 ? 'table-row-safe' : ''}>
                  <td style={{ fontWeight: 800 }}>#{t.trip_id}</td>
                  {selectedDriverId === 'all' && (
                    <td style={{color: 'var(--accent-blue)', fontWeight: 800, cursor: 'pointer'}} onClick={() => setSelectedDriverId(t.driver_id)}>
                      #{t.driver_id}
                    </td>
                  )}
                  <td>{parseFloat(t.avg_speed||'0').toFixed(1)} km/h</td>
                  <td style={{ color: t.sudden_accel_rate > 0.1 ? 'var(--accent-yellow)' : '' }}>{(t.sudden_accel_rate * 100).toFixed(1)}%</td>
                  <td style={{ color: t.harsh_braking_rate > 0.1 ? 'var(--accent-red)' : '' }}>{(t.harsh_braking_rate * 100).toFixed(1)}%</td>
                  <td><span className={`badge ${(t.risk_category||'').toLowerCase()}`}>{t.risk_score}</span></td>
                  <td>{t.behavior_label}</td>
                  <td>{t.is_anomaly === -1 ? <span style={{color: 'var(--accent-red)', fontWeight: 'bold'}}>⚠ YES</span> : <span style={{color: 'var(--text-muted)'}}>-</span>}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

export default App;
