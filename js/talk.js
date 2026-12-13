/* 마음 대화 — 마으미와 채팅
 * - respond(text): 위기 판정 → 감정 판별 → 공감 답변 { emotion, text, crisis, help_lines }
 *   (AI API 연결 전 단계: 규칙 기반 답변. 나중에 AI 답변으로 바꿔 끼우는 자리)
 * - 위험 표현이 보이면 일반 답변 대신 도움 기관 안내를 먼저 돌려준다
 * - 같은 감정이 이어져도 답이 반복되지 않게 차례로 돌린다
 */
(function (root, factory) {
  var api = factory(root.MaeumiCrisis || (typeof require === 'function' ? require('./crisis') : null),
    root.MaeumiCharacter || (typeof require === 'function' ? require('./character') : null));
  if (typeof module === 'object' && module.exports) module.exports = api;
  root.MaeumiTalk = api;
})(typeof window !== 'undefined' ? window : globalThis, function (Crisis, Character) {
  'use strict';

  var GREETING = '안녕하세요, 마으미예요! 오늘 하루는 어땠어요? 편하게 아무 이야기나 들려줘요.';
  var CRISIS_REPLY = '많이 힘들었죠. 그 마음을 혼자 견디지 않았으면 좋겠어요. 지금 바로 이야기를 들어 줄 수 있는 곳이 있어요.';

  var REPLIES = {
    happy: ['와, 정말 좋은 일이네요! 어떤 순간이 제일 기뻤어요?',
      '듣는 저도 기분이 좋아져요. 오늘의 좋은 기분, 일기로도 남겨 볼까요?'],
    excited: ['두근두근한 마음이 여기까지 전해져요! 뭐가 제일 기대돼요?',
      '신나는 일이 생겼군요! 더 자세히 들려줘요.'],
    love: ['따뜻한 마음이 느껴져요. 그 마음을 직접 전해 봐도 좋을 것 같아요.',
      '고마운 사람이 곁에 있다는 건 참 든든한 일이에요.'],
    surprised: ['헉, 정말 놀랐겠어요! 그다음엔 어떻게 됐어요?',
      '세상에, 예상 못 한 일이었네요. 지금 마음은 좀 괜찮아요?'],
    curious: ['같이 생각해 봐요. 어떤 점이 제일 궁금해요?',
      '좋은 질문이에요. 지금은 어떻게 생각하고 있어요?'],
    crying: ['많이 속상했겠어요. 그 마음, 여기 다 털어놓아도 괜찮아요.',
      '울고 싶을 땐 울어도 괜찮아요. 무슨 일이 있었는지 천천히 말해 줄래요?'],
    gloomy: ['마음이 무거운 날이네요. 오늘 중에 제일 힘들었던 순간은 언제였어요?',
      '힘든 마음을 꺼내 줘서 고마워요. 지금 몸은 좀 괜찮아요?'],
    angry: ['그건 화날 만해요! 어떤 부분이 제일 속상했어요?',
      '화가 나는 게 당연해요. 숨 한 번 크게 쉬고 천천히 얘기해 볼까요?'],
    worried: ['걱정이 많이 되는군요. 제일 마음에 걸리는 걸 하나만 골라 볼까요?',
      '불안한 마음이 드는 건 자연스러운 일이에요. 지금 할 수 있는 작은 일부터 같이 찾아봐요.'],
    nervous: ['긴장되는 게 당연해요. 4초 들이쉬고 6초 내쉬기, 같이 해 볼래요?',
      '떨리는 건 그만큼 잘하고 싶다는 뜻이에요. 충분히 잘하고 있어요.'],
    sleepy: ['오늘 정말 애썼어요. 따뜻한 물 한 잔 마시고 푹 쉬어요.',
      '많이 지쳤군요. 오늘은 스스로에게 쉬는 시간을 꼭 선물해 줘요.'],
    sulky: ['그냥 그런 날도 있죠. 오늘 하루 중 그나마 괜찮았던 순간이 있었어요?',
      '기운이 안 나는 날이군요. 좋아하는 음악 한 곡 들어 보는 건 어때요?'],
    neutral: ['그랬군요. 그때 기분은 어땠어요?',
      '이야기해 줘서 고마워요. 조금 더 들려줄래요?',
      '음음, 듣고 있어요. 그 일이 마음에 어떻게 남았어요?']
  };

  function create() {
    var turn = {};
    function pick(emotion) {
      var list = REPLIES[emotion] || REPLIES.neutral;
      var i = turn[emotion] || 0;
      turn[emotion] = i + 1;
      return list[i % list.length];
    }
    function respond(text) {
      var check = Crisis.detectOffline(text);
      if (check.is_crisis) {
        return { emotion: 'crisis', text: CRISIS_REPLY, crisis: true, help_lines: check.help_lines };
      }
      var emotion = Character.detectEmotion(text);
      var key = REPLIES[emotion] ? emotion : 'neutral';
      return { emotion: emotion, text: pick(key), crisis: false, help_lines: {} };
    }
    return { respond: respond };
  }

  return { create: create, GREETING: GREETING, REPLIES: REPLIES, CRISIS_REPLY: CRISIS_REPLY };
});
