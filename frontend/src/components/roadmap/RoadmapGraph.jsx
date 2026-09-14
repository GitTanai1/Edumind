import { useEffect, useId, useMemo, useRef, useState } from 'react';
import mermaid from 'mermaid';
import { Hand, Maximize2, Minimize2, Minus, Plus, RotateCcw } from 'lucide-react';

let initialized = false;
const clean = (value = '') => String(value).replace(/["`]/g, "'").replace(/[\n\r]/g, ' ').trim();
const clampZoom = value => Math.max(.55, Math.min(2, +value.toFixed(2)));

function graphDefinition(modules) {
  const idsByTitle = new Map(modules.map((module, index) => [clean(module.title).toLowerCase(), `module_${index}`]));
  const nodes = modules.map((module, index) => {
    const status = String(module.status || 'AVAILABLE').toUpperCase();
    const style = status === 'MASTERED' || status === 'COMPLETED' ? 'mastered' : status === 'LEARNING' || status === 'IN_PROGRESS' ? 'learning' : status === 'LOCKED' ? 'locked' : 'available';
    return `module_${index}["${index + 1}. ${clean(module.title)}"]:::${style}`;
  });
  const edges = [];
  modules.forEach((module, index) => {
    const prerequisites = Array.isArray(module.prerequisites) ? module.prerequisites : [];
    const matched = prerequisites.map(item => idsByTitle.get(clean(typeof item === 'string' ? item : item?.title).toLowerCase())).filter(Boolean);
    (matched.length ? matched : index ? [`module_${index - 1}`] : []).forEach(source => edges.push(`${source} --> module_${index}`));
  });
  return `flowchart TD\n  ${nodes.join('\n  ')}\n  ${edges.join('\n  ')}\n  classDef available fill:#fffdf8,stroke:#b9ad95,color:#233327,stroke-width:1.5px\n  classDef learning fill:#e2ead4,stroke:#526f3e,color:#233327,stroke-width:3px\n  classDef mastered fill:#52733e,stroke:#52733e,color:#ffffff,stroke-width:2px\n  classDef locked fill:#eee9de,stroke:#cfc6b4,color:#777066,stroke-dasharray: 4 3`;
}

export default function RoadmapGraph({ modules = [], onSelectModule }) {
  const graphRef = useRef(null); const stageRef = useRef(null); const sectionRef = useRef(null); const dragRef = useRef(null); const draggedRef = useRef(false); const instanceId = useId().replace(/:/g, '');
  const [zoom, setZoom] = useState(1); const [hoveredIndex, setHoveredIndex] = useState(null); const [isFullscreen, setIsFullscreen] = useState(false); const [isPanning, setIsPanning] = useState(false);
  const definition = useMemo(() => graphDefinition(modules), [modules]);
  useEffect(() => { const sync = () => setIsFullscreen(document.fullscreenElement === sectionRef.current); document.addEventListener('fullscreenchange', sync); return () => document.removeEventListener('fullscreenchange', sync); }, []);
  useEffect(() => {
    let mounted = true;
    async function renderGraph() {
      if (!modules.length || !graphRef.current) return;
      try {
        if (!initialized) { mermaid.initialize({ startOnLoad: false, securityLevel: 'strict', theme: 'base', themeVariables: { fontFamily: 'DM Sans, sans-serif', primaryColor: '#fffdf8', primaryTextColor: '#233327', primaryBorderColor: '#b9ad95', lineColor: '#8d957d', tertiaryColor: '#e2ead4' }, flowchart: { curve: 'basis', htmlLabels: true, nodeSpacing: 42, rankSpacing: 58, useMaxWidth: false } }); initialized = true; }
        const { svg } = await mermaid.render(`roadmap-${instanceId}`, definition);
        if (!mounted || !graphRef.current) return;
        graphRef.current.innerHTML = svg; graphRef.current.querySelector('svg')?.setAttribute('role', 'img');
      } catch (renderError) { console.error('Roadmap diagram render failed', renderError); if (mounted && graphRef.current) graphRef.current.innerHTML = '<p class="roadmap-graph-error">The visual path could not load. You can still use the module list below.</p>'; }
    }
    renderGraph(); return () => { mounted = false; };
  }, [definition, instanceId, modules.length]);
  const findIndex = event => { const match = event.target.closest?.('.node')?.id?.match(/module_(\d+)/); return match ? Number(match[1]) : null; };
  const toggleFullscreen = async () => { try { if (document.fullscreenElement) await document.exitFullscreen(); else await sectionRef.current?.requestFullscreen(); } catch { /* Browser policy can reject fullscreen without a direct user gesture. */ } };
  const beginPan = event => { if (event.button !== 0 || !stageRef.current) return; draggedRef.current = false; dragRef.current = { x: event.clientX, y: event.clientY, left: stageRef.current.scrollLeft, top: stageRef.current.scrollTop }; event.currentTarget.setPointerCapture?.(event.pointerId); setIsPanning(true); };
  const pan = event => { const start = dragRef.current; if (!start || !stageRef.current) return; const dx = event.clientX - start.x; const dy = event.clientY - start.y; if (Math.abs(dx) + Math.abs(dy) > 4) draggedRef.current = true; stageRef.current.scrollLeft = start.left - dx; stageRef.current.scrollTop = start.top - dy; };
  const endPan = () => { dragRef.current = null; setIsPanning(false); };
  const selected = hoveredIndex === null ? null : modules[hoveredIndex];
  if (!modules.length) return null;
  return <section ref={sectionRef} className={`roadmap-graph ${isFullscreen ? 'is-fullscreen' : ''}`} aria-label="Interactive roadmap graph">
    <div className="roadmap-graph-head"><div><p className="eyebrow">Interactive path</p><h3>Explore the prerequisite graph</h3><p>Drag to pan, scroll to zoom, and select a module to inspect its syllabus.</p></div><div className="roadmap-graph-controls" aria-label="Diagram controls"><button onClick={() => setZoom(value => clampZoom(value - .15))} aria-label="Zoom out"><Minus size={16}/></button><span>{Math.round(zoom * 100)}%</span><button onClick={() => setZoom(value => clampZoom(value + .15))} aria-label="Zoom in"><Plus size={16}/></button><button onClick={() => setZoom(1)} aria-label="Reset zoom and view"><RotateCcw size={15}/></button><button onClick={toggleFullscreen} aria-label={isFullscreen ? 'Exit fullscreen' : 'Open roadmap fullscreen'}>{isFullscreen ? <Minimize2 size={15}/> : <Maximize2 size={15}/>}</button></div></div>
    <div ref={stageRef} className={`roadmap-graph-stage ${isPanning ? 'is-panning' : ''}`} onPointerDown={beginPan} onPointerMove={event => { pan(event); setHoveredIndex(findIndex(event)); }} onPointerUp={endPan} onPointerCancel={endPan} onPointerLeave={() => { endPan(); setHoveredIndex(null); }} onClick={event => { const index = findIndex(event); if (!draggedRef.current && index !== null) onSelectModule?.(modules[index]); }} onWheel={event => { event.preventDefault(); setZoom(value => clampZoom(value + (event.deltaY < 0 ? .1 : -.1))); }}>
      <div className="roadmap-mermaid" ref={graphRef} style={{ transform: `scale(${zoom})` }}/>
      <div className="roadmap-pan-tip"><Hand size={14}/> Drag to explore</div>
    </div>
    <div className={`roadmap-hover-card ${selected ? 'is-visible' : ''}`} aria-live="polite">{selected ? <><b>{selected.title}</b><span>{selected.description || 'Select this module to explore its learning objectives.'}</span></> : <span>Hover a module to preview it, then click it to open the syllabus.</span>}</div>
  </section>;
}
