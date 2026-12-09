// Enhanced tutorial and guidance system
// Context-sensitive hints, interactive tutorial, and mission guidance
import { t } from '../i18n.js';

export class TutorialSystem {
  constructor() {
    this.currentStep = 0;
    this.completed = false;
    this.hints = [];
    this.activeHint = null;
    this.hintTimer = 0;
    this.tutorialActive = false;

    // Tutorial steps
    this.steps = [
      {
        id: 'welcome',
        title: t('欢迎来到 RED STARBASE'),
        text: t('驾驶火星漫游车探索星舰基地'),
        duration: 4000,
        icon: '🚀'
      },
      {
        id: 'movement',
        title: t('基础驾驶'),
        text: t('WASD 或方向键控制漫游车移动'),
        duration: 3500,
        icon: '🎮',
        keys: ['W', 'A', 'S', 'D']
      },
      {
        id: 'drift',
        title: t('漂移过弯'),
        text: t('按住空格键 + 转向 = 漂移'),
        duration: 3500,
        icon: '💨',
        keys: ['Space']
      },
      {
        id: 'interact',
        title: t('交互系统'),
        text: t('靠近发光物体按 E 键交互'),
        duration: 3500,
        icon: '⚡',
        keys: ['E']
      },
      {
        id: 'drone',
        title: t('无人机探索'),
        text: t('按 V 键切换无人机飞行模式'),
        duration: 3500,
        icon: '🚁',
        keys: ['V']
      },
      {
        id: 'photo',
        title: t('拍照模式'),
        text: t('按 P 键进入拍照模式，自由调整视角'),
        duration: 3500,
        icon: '📷',
        keys: ['P']
      },
      {
        id: 'mission',
        title: t('任务系统'),
        text: t('完成左上角显示的任务目标'),
        duration: 3500,
        icon: '📋'
      }
    ];

    // Context-sensitive hints
    this.contextHints = {
      nearPad: {
        text: t('驶上光台重启电网'),
        icon: '⚡',
        duration: 3000
      },
      nearLeak: {
        text: t('按住 E 修复泄漏'),
        icon: '🔧',
        duration: 3000
      },
      nearSample: {
        text: t('靠近采集火星样本'),
        icon: '💎',
        duration: 3000
      },
      lowBattery: {
        text: t('电量不足 - 返回光台充电'),
        icon: '🔋',
        duration: 4000
      },
      storm: {
        text: t('沙暴来临 - 注意导航'),
        icon: '🌪️',
        duration: 4000
      }
    };
  }

  start() {
    this.tutorialActive = true;
    this.currentStep = 0;
    this.showStep();
  }

  showStep() {
    if (this.currentStep >= this.steps.length) {
      this.completed = true;
      this.tutorialActive = false;
      return;
    }

    const step = this.steps[this.currentStep];
    this.activeHint = step;
    this.hintTimer = step.duration;

    // Create hint element
    this.renderHint(step);
  }

  renderHint(step) {
    // Remove existing hint
    const existing = document.getElementById('tutorial-hint');
    if (existing) existing.remove();

    const hint = document.createElement('div');
    hint.id = 'tutorial-hint';
    hint.className = 'tutorial-hint';
    hint.innerHTML = `
      <div class="tutorial-icon">${step.icon}</div>
      <div class="tutorial-content">
        <div class="tutorial-title">${step.title}</div>
        <div class="tutorial-text">${step.text}</div>
        ${step.keys ? `<div class="tutorial-keys">${step.keys.map(k => `<kbd>${k}</kbd>`).join('')}</div>` : ''}
      </div>
      <button class="tutorial-skip">${t('跳过教程')}</button>
    `;

    document.body.appendChild(hint);

    // Animate in
    requestAnimationFrame(() => {
      hint.classList.add('show');
    });

    // Skip button
    hint.querySelector('.tutorial-skip').onclick = () => {
      this.skip();
    };

    // Auto advance
    setTimeout(() => {
      if (this.activeHint === step) {
        this.nextStep();
      }
    }, step.duration);
  }

  nextStep() {
    this.currentStep++;
    this.showStep();
  }

  skip() {
    this.tutorialActive = false;
    this.completed = true;
    const hint = document.getElementById('tutorial-hint');
    if (hint) hint.remove();
  }

  showContextHint(type) {
    const hint = this.contextHints[type];
    if (!hint) return;

    // Remove existing context hint
    const existing = document.getElementById('context-hint');
    if (existing) existing.remove();

    const el = document.createElement('div');
    el.id = 'context-hint';
    el.className = 'context-hint';
    el.innerHTML = `
      <span class="context-icon">${hint.icon}</span>
      <span class="context-text">${hint.text}</span>
    `;

    document.body.appendChild(el);

    requestAnimationFrame(() => {
      el.classList.add('show');
    });

    setTimeout(() => {
      el.classList.remove('show');
      setTimeout(() => el.remove(), 300);
    }, hint.duration);
  }

  update(dt) {
    if (!this.tutorialActive) return;

    this.hintTimer -= dt * 1000;
    if (this.hintTimer <= 0) {
      this.nextStep();
    }
  }

  destroy() {
    const hint = document.getElementById('tutorial-hint');
    if (hint) hint.remove();
    const context = document.getElementById('context-hint');
    if (context) context.remove();
  }
}

// Add CSS styles for tutorial
const style = document.createElement('style');
style.textContent = `
  .tutorial-hint {
    position: fixed;
    bottom: 100px;
    left: 50%;
    transform: translateX(-50%) translateY(20px);
    background: rgba(10, 8, 6, 0.92);
    border: 1px solid var(--line, rgba(255,150,60,0.28));
    border-radius: 12px;
    padding: 20px 28px;
    display: flex;
    align-items: center;
    gap: 16px;
    z-index: 100;
    opacity: 0;
    transition: opacity 0.3s, transform 0.3s;
    backdrop-filter: blur(10px);
    max-width: 500px;
  }
  .tutorial-hint.show {
    opacity: 1;
    transform: translateX(-50%) translateY(0);
  }
  .tutorial-icon {
    font-size: 36px;
    flex-shrink: 0;
  }
  .tutorial-content {
    flex: 1;
  }
  .tutorial-title {
    font-size: 16px;
    font-weight: 700;
    color: var(--amber, #ffb347);
    margin-bottom: 4px;
    letter-spacing: 0.05em;
  }
  .tutorial-text {
    font-size: 13px;
    color: #d8ccb6;
    line-height: 1.5;
  }
  .tutorial-keys {
    margin-top: 8px;
    display: flex;
    gap: 6px;
  }
  .tutorial-keys kbd {
    background: rgba(255,255,255,0.1);
    border: 1px solid rgba(255,255,255,0.2);
    border-radius: 4px;
    padding: 2px 8px;
    font-family: var(--mono, monospace);
    font-size: 12px;
    color: #fff;
  }
  .tutorial-skip {
    background: none;
    border: 1px solid rgba(255,255,255,0.2);
    color: #8a8478;
    padding: 6px 12px;
    border-radius: 6px;
    cursor: pointer;
    font-size: 12px;
    transition: all 0.2s;
  }
  .tutorial-skip:hover {
    border-color: var(--amber, #ffb347);
    color: var(--amber, #ffb347);
  }
  .context-hint {
    position: fixed;
    top: 100px;
    left: 50%;
    transform: translateX(-50%) translateY(-10px);
    background: rgba(10, 8, 6, 0.88);
    border: 1px solid var(--cyan, #7fd4ff);
    border-radius: 999px;
    padding: 10px 20px;
    display: flex;
    align-items: center;
    gap: 10px;
    z-index: 90;
    opacity: 0;
    transition: opacity 0.3s, transform 0.3s;
    backdrop-filter: blur(8px);
  }
  .context-hint.show {
    opacity: 1;
    transform: translateX(-50%) translateY(0);
  }
  .context-icon {
    font-size: 20px;
  }
  .context-text {
    font-size: 14px;
    color: #e8dcc8;
    letter-spacing: 0.03em;
  }
  .drone-hud {
    position: fixed;
    top: 80px;
    right: 20px;
    background: rgba(10, 8, 6, 0.88);
    border: 1px solid var(--cyan, #7fd4ff);
    border-radius: 10px;
    padding: 14px 18px;
    display: none;
    flex-direction: column;
    gap: 8px;
    z-index: 85;
    backdrop-filter: blur(8px);
    min-width: 140px;
  }
  .drone-stat {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
  }
  .stat-label {
    font-size: 11px;
    color: #8a8478;
    letter-spacing: 0.06em;
    font-family: var(--mono, monospace);
  }
  .stat-value {
    font-size: 13px;
    color: var(--cyan, #7fd4ff);
    font-weight: 600;
    font-family: var(--mono, monospace);
  }
`;
document.head.appendChild(style);
