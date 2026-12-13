/* Jest(jsdom) 공통 준비: 실제 브라우저에는 있지만 jsdom 에는 없는 것들을 채운다 */
const { TextEncoder } = require('util');

if (typeof global.TextEncoder === 'undefined') global.TextEncoder = TextEncoder;
// jsdom 은 canvas 를 구현하지 않아 getContext 호출마다 "not implemented" 오류를 찍는다.
// 기본은 '캔버스 없음'(null) 으로 두고, 그림판 테스트에서 필요할 때 가짜 context 로 바꾼다.
if (typeof HTMLCanvasElement !== 'undefined') HTMLCanvasElement.prototype.getContext = () => null;
