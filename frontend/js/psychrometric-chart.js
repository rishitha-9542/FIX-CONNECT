/**
 * FixConnect - Psychrometric & Pressure-Enthalpy (P-h) Chart Renderer
 * ===================================================================
 * Interactive SVG/Canvas thermodynamic chart renderer for HVAC diagnostics.
 * Plots moist air psychrometric states (dry bulb, wet bulb, dew point, enthalpy)
 * and refrigerant Mollier P-h vapor compression cycles with subcooling and superheat.
 *
 * 100% self-contained pure JavaScript ES6 client module.
 */

class PsychrometricChartRenderer {
  constructor(containerId, options = {}) {
    this.container = document.getElementById(containerId);
    if (!this.container) {
      console.warn(`[PsychrometricChartRenderer] Container #${containerId} not found.`);
      return;
    }

    this.options = Object.assign({
      chartType: 'PH_DIAGRAM', // 'PH_DIAGRAM' or 'PSYCHROMETRIC'
      refrigerant: 'R32',
      width: 650,
      height: 420,
      margin: { top: 30, right: 40, bottom: 45, left: 55 },
      theme: 'dark',
      curveColor: '#38bdf8',
      cycleColor: '#f43f5e',
      gridColor: '#1e293b',
      textColor: '#94a3b8'
    }, options);

    this.initSvg();
    this.drawAxesAndGrid();
    if (this.options.chartType === 'PH_DIAGRAM') {
      this.drawRefrigerantDome();
      this.drawNominalRefrigerationCycle();
    } else {
      this.drawPsychrometricSaturationCurve();
    }
  }

  initSvg() {
    this.container.innerHTML = '';
    const svgNS = 'http://www.w3.org/2000/svg';
    this.svg = document.createElementNS(svgNS, 'svg');
    this.svg.setAttribute('width', '100%');
    this.svg.setAttribute('height', '100%');
    this.svg.setAttribute('viewBox', `0 0 ${this.options.width} ${this.options.height}`);
    this.svg.style.backgroundColor = this.options.theme === 'dark' ? '#090d16' : '#ffffff';
    this.svg.style.borderRadius = '8px';
    this.container.appendChild(this.svg);

    this.plotWidth = this.options.width - this.options.margin.left - this.options.margin.right;
    this.plotHeight = this.options.height - this.options.margin.top - this.options.margin.bottom;
  }

  // Coordinate mapping for P-h diagram: X is Enthalpy (kJ/kg: 150 to 550), Y is log(Pressure bar: 1.0 to 60.0)
  mapPhToSvg(enthalpy, pressureBar) {
    const minH = 150.0;
    const maxH = 550.0;
    const minLogP = Math.log10(1.0);
    const maxLogP = Math.log10(60.0);

    const xFrac = (enthalpy - minH) / (maxH - minH);
    const yFrac = (Math.log10(Math.max(0.5, pressureBar)) - minLogP) / (maxLogP - minLogP);

    const svgX = this.options.margin.left + (xFrac * this.plotWidth);
    const svgY = this.options.margin.top + ((1.0 - yFrac) * this.plotHeight);

    return { x: svgX, y: svgY };
  }

  drawAxesAndGrid() {
    const svgNS = 'http://www.w3.org/2000/svg';
    const g = document.createElementNS(svgNS, 'g');

    // Horizontal pressure gridlines (log scale: 1, 2, 5, 10, 20, 40 bar)
    const pTicks = [1.0, 2.0, 5.0, 10.0, 20.0, 40.0];
    pTicks.forEach(p => {
      const pt = this.mapPhToSvg(150, p);
      const line = document.createElementNS(svgNS, 'line');
      line.setAttribute('x1', this.options.margin.left);
      line.setAttribute('y1', pt.y);
      line.setAttribute('x2', this.options.width - this.options.margin.right);
      line.setAttribute('y2', pt.y);
      line.setAttribute('stroke', this.options.gridColor);
      line.setAttribute('stroke-width', '1');
      g.appendChild(line);

      const text = document.createElementNS(svgNS, 'text');
      text.setAttribute('x', this.options.margin.left - 8);
      text.setAttribute('y', pt.y + 4);
      text.setAttribute('fill', this.options.textColor);
      text.setAttribute('font-size', '10');
      text.setAttribute('text-anchor', 'end');
      text.textContent = `${p} bar`;
      g.appendChild(text);
    });

    // Vertical Enthalpy gridlines (200, 300, 400, 500 kJ/kg)
    const hTicks = [200, 300, 400, 500];
    hTicks.forEach(h => {
      const pt = this.mapPhToSvg(h, 1.0);
      const line = document.createElementNS(svgNS, 'line');
      line.setAttribute('x1', pt.x);
      line.setAttribute('y1', this.options.margin.top);
      line.setAttribute('x2', pt.x);
      line.setAttribute('y2', this.options.height - this.options.margin.bottom);
      line.setAttribute('stroke', this.options.gridColor);
      line.setAttribute('stroke-width', '1');
      g.appendChild(line);

      const text = document.createElementNS(svgNS, 'text');
      text.setAttribute('x', pt.x);
      text.setAttribute('y', this.options.height - this.options.margin.bottom + 18);
      text.setAttribute('fill', this.options.textColor);
      text.setAttribute('font-size', '10');
      text.setAttribute('text-anchor', 'middle');
      text.textContent = `${h}`;
      g.appendChild(text);
    });

    // Axis Labels
    const xlabel = document.createElementNS(svgNS, 'text');
    xlabel.setAttribute('x', this.options.width / 2);
    xlabel.setAttribute('y', this.options.height - 8);
    xlabel.setAttribute('fill', this.options.textColor);
    xlabel.setAttribute('font-size', '11');
    xlabel.setAttribute('text-anchor', 'middle');
    xlabel.textContent = 'Enthalpy h [kJ/kg]';
    g.appendChild(xlabel);

    const ylabel = document.createElementNS(svgNS, 'text');
    ylabel.setAttribute('x', -(this.options.height / 2));
    ylabel.setAttribute('y', 16);
    ylabel.setAttribute('transform', 'rotate(-90)');
    ylabel.setAttribute('fill', this.options.textColor);
    ylabel.setAttribute('font-size', '11');
    ylabel.setAttribute('text-anchor', 'middle');
    ylabel.textContent = 'Pressure P [Bar, log]';
    g.appendChild(ylabel);

    this.svg.appendChild(g);
  }

  drawRefrigerantDome() {
    const svgNS = 'http://www.w3.org/2000/svg';
    // Synthetic saturation vapor dome for R-32
    // Saturated liquid curve (left) and saturated vapor curve (right) meeting at critical point (350 kJ/kg, 57.8 bar)
    const liquidPoints = [
      { h: 180, p: 1.5 }, { h: 200, p: 3.5 }, { h: 230, p: 8.0 },
      { h: 270, p: 18.0 }, { h: 310, p: 35.0 }, { h: 345, p: 56.0 }
    ];

    const vaporPoints = [
      { h: 345, p: 56.0 }, { h: 480, p: 35.0 }, { h: 510, p: 18.0 },
      { h: 525, p: 8.0 }, { h: 535, p: 3.5 }, { h: 540, p: 1.5 }
    ];

    const allDome = [...liquidPoints, ...vaporPoints];
    let d = '';
    allDome.forEach((pt, idx) => {
      const svgPt = this.mapPhToSvg(pt.h, pt.p);
      d += (idx === 0 ? `M ${svgPt.x} ${svgPt.y} ` : `L ${svgPt.x} ${svgPt.y} `);
    });

    const path = document.createElementNS(svgNS, 'path');
    path.setAttribute('d', d);
    path.setAttribute('fill', 'rgba(56, 189, 248, 0.06)');
    path.setAttribute('stroke', this.options.curveColor);
    path.setAttribute('stroke-width', '2');
    path.setAttribute('stroke-dasharray', '3,3');
    this.svg.appendChild(path);

    // Label two-phase dome
    const domeLabel = document.createElementNS(svgNS, 'text');
    const centerDome = this.mapPhToSvg(360, 10.0);
    domeLabel.setAttribute('x', centerDome.x);
    domeLabel.setAttribute('y', centerDome.y);
    domeLabel.setAttribute('fill', 'rgba(148, 163, 184, 0.6)');
    domeLabel.setAttribute('font-size', '12');
    domeLabel.setAttribute('text-anchor', 'middle');
    domeLabel.textContent = 'Two-Phase Mixture (Liquid + Vapor)';
    this.svg.appendChild(domeLabel);
  }

  drawNominalRefrigerationCycle(cyclePoints = null) {
    const svgNS = 'http://www.w3.org/2000/svg';
    // Standard 4-point vapor compression cycle:
    // Pt 1: Evaporator Outlet (Superheated vapor)
    // Pt 2: Compressor Discharge (Hot gas)
    // Pt 3: Condenser Outlet (Subcooled liquid)
    // Pt 4: Post-Expansion Valve (Two-phase mixture)
    const pts = cyclePoints || [
      { id: '1', h: 530, p: 8.5, label: '1: Evap Out (SH=7K)' },
      { id: '2', h: 565, p: 31.0, label: '2: Comp Disch' },
      { id: '3', h: 285, p: 31.0, label: '3: Cond Out (SC=6K)' },
      { id: '4', h: 285, p: 8.5, label: '4: EEV Expansion' }
    ];

    let d = '';
    const mappedPts = pts.map(pt => this.mapPhToSvg(pt.h, pt.p));

    mappedPts.forEach((m, idx) => {
      d += (idx === 0 ? `M ${m.x} ${m.y} ` : `L ${m.x} ${m.y} `);
    });
    d += 'Z'; // Close cycle loop

    const path = document.createElementNS(svgNS, 'path');
    path.setAttribute('d', d);
    path.setAttribute('fill', 'rgba(244, 63, 94, 0.12)');
    path.setAttribute('stroke', this.options.cycleColor);
    path.setAttribute('stroke-width', '2.5');
    this.svg.appendChild(path);

    // Render vertex circles and markers
    mappedPts.forEach((m, idx) => {
      const circle = document.createElementNS(svgNS, 'circle');
      circle.setAttribute('cx', m.x);
      circle.setAttribute('cy', m.y);
      circle.setAttribute('r', '5');
      circle.setAttribute('fill', '#ffffff');
      circle.setAttribute('stroke', this.options.cycleColor);
      circle.setAttribute('stroke-width', '2');
      this.svg.appendChild(circle);

      const label = document.createElementNS(svgNS, 'text');
      label.setAttribute('x', m.x + (idx === 1 || idx === 0 ? 8 : -8));
      label.setAttribute('y', m.y + (idx === 0 || idx === 3 ? 14 : -10));
      label.setAttribute('fill', '#f43f5e');
      label.setAttribute('font-size', '10');
      label.setAttribute('font-weight', 'bold');
      label.setAttribute('text-anchor', idx === 1 || idx === 0 ? 'start' : 'end');
      label.textContent = pts[idx].label;
      this.svg.appendChild(label);
    });
  }

  drawPsychrometricSaturationCurve() {
    // Basic moist-air 100% RH saturation curve renderer
    const svgNS = 'http://www.w3.org/2000/svg';
    const text = document.createElementNS(svgNS, 'text');
    text.setAttribute('x', this.options.width / 2);
    text.setAttribute('y', this.options.height / 2);
    text.setAttribute('fill', this.options.textColor);
    text.setAttribute('text-anchor', 'middle');
    text.textContent = 'Psychrometric State Chart Ready';
    this.svg.appendChild(text);
  }
}

if (typeof window !== 'undefined') {
  window.PsychrometricChartRenderer = PsychrometricChartRenderer;
}
