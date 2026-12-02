const { openGame } = require('./harness/lib');
const path = require('path');
(async () => {
  const g = await openGame(path.join(__dirname, '..', 'Rescue_Runner.sb3'), 5);
  await g.flag(); await g.step(4); await g.tap(' '); await g.step(50);
  await g.key('ArrowRight', true); await g.step(15); await g.shot('out/a_right.png'); await g.key('ArrowRight', false);
  await g.key('ArrowLeft', true); await g.step(25); await g.shot('out/a_left.png'); await g.key('ArrowLeft', false);
  await g.key(' ', true); await g.step(6); await g.key(' ', false); await g.shot('out/a_jump.png'); await g.step(40);
  await g.setV('Water Level', -80); await g.key('ArrowRight', true); await g.step(12); await g.shot('out/a_wade.png'); await g.key('ArrowRight', false);
  await g.close();
})();
