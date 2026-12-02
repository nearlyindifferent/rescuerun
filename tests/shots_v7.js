const { openGame } = require('./harness/lib');
const path = require('path');
(async () => {
  const g = await openGame(path.join(__dirname, '..', 'Rescue_Runner.sb3'), 11);
  await g.flag(); await g.step(4); await g.shot('out/v_title.png');
  await g.tap(' '); await g.step(50); await g.shot('out/v_play.png');
  await g.key('ArrowRight', true); await g.step(10); await g.key('ArrowRight', false);
  await g.setV('Water Level', -112); await g.step(4); await g.shot('out/v_splash.png');
  await g.setV('Water Level', -40); await g.key('ArrowLeft', true); await g.step(30); await g.shot('out/v_swim.png'); await g.key('ArrowLeft', false);
  await g.setV('Water Level', 60); await g.step(40); await g.shot('out/v_high.png');
  await g.close();
})();
