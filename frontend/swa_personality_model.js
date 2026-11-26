(() => {
  const addedOptions = {
    0: "Plotting a talent of my own. My lore is different.",
    1: "Something else. My phone deserves its own documentary.",
    2: "Something else. Give me the mic and I'll explain.",
    3: "None of these. My personality is a limited edition.",
    4: "My life needs a title that hasn't been invented yet.",
    5: "Somewhere else. I'm claiming a different adventure.",
    6: "Something completely different. My algorithm knows me better.",
    7: "A world of my own. The writers could never.",
    8: "Something else. My ideal day is a different kind of vibe.",
    9: "I'm basically an original character. No comparisons.",
    10: "Something else. My spending habits are a different story.",
    12: "Something else. My ₹1 lakh plan is elite.",
    13: "Something else. My dream skill is underrated.",
    14: "Something else. My friends have their own lore about me.",
    15: "Something else. I feel most myself in my own way.",
    16: "Something else. I'm craving something different.",
    17: "Something else. People don't always get my vibe.",
    18: "Something else. I need a different kind of reset.",
    19: "My story, my rules. The rest is background noise.",
  };

  window.SWAPersonalityModel = {
    affirmations: {
      A: "I don't need to be fearless to believe in myself. I just need to keep showing up.",
      B: "I give myself permission to slow down. Not everything needs to be figured out today.",
      C: "Small steps, repeated with intention, can take me further than perfect plans ever will.",
      D: "I deserve connections where I can be myself without having to earn my place.",
      E: "I don't need the entire map. I just need the courage to take my next step.",
      F: "My life doesn't have to be perfectly planned to be beautifully lived.",
      AB: "I can build confidence without rushing myself. Peace and progress can exist together.",
      AC: "I can trust myself to grow. Confidence is built through the small promises I keep.",
      AD: "I can be confident in who I am and still need people who genuinely understand me.",
      AE: "I may not know where I'm going yet, but I can believe in myself while I figure it out.",
      AF: "I can take up space, make mistakes, laugh loudly and still be growing into myself.",
      BC: "I don't have to force progress. A peaceful mind and consistent effort can move me forward.",
      BD: "Peace grows when I surround myself with people who let me be myself.",
      BE: "It's okay to pause when the future feels blurry. Clarity often arrives when I stop rushing.",
      BF: "I can protect my peace and still make room for joy, laughter and unexpected adventures.",
      CD: "Discipline doesn't mean doing everything alone. I can grow and lean on people too.",
      CE: "I can build my future one small action at a time, even when I don't know the full plan.",
      CF: "Discipline can make space for adventure. I don't have to choose between growth and joy.",
      DE: "The right people won't require me to have my whole future figured out.",
      DF: "Life is better when I make space for people, spontaneous moments and memories worth keeping.",
      EF: "I can explore the unknown without having all the answers. Sometimes the journey is the clarity.",
      ABC: "I can trust myself, protect my peace and keep making progress at my own pace.",
      ABD: "I am learning to believe in myself, protect my peace and find people who accept the real me.",
      ABE: "I can be calm about what I don't know and confident about the steps I choose to take.",
      ABF: "I can grow into myself without rushing, and I can enjoy the journey along the way.",
      ACD: "I can grow with courage, stay consistent and build relationships where I feel valued.",
      ACE: "Confidence grows when I take small steps toward the future I want.",
      ACF: "I can challenge myself, trust my abilities and still leave room for fun along the way.",
      ADE: "I can believe in who I am, surround myself with genuine people and discover my path in my own time.",
      ADF: "I deserve to be confident, connected and free to experience life beyond my comfort zone.",
      AEF: "I don't need certainty to believe in myself, explore new possibilities and enjoy where life takes me.",
      BCD: "I can move gently, stay consistent and build meaningful connections without losing myself.",
      BCE: "I can find clarity through patience and progress, not pressure.",
      BCF: "I can be intentional without being rigid. Peace, progress and joy can coexist.",
      BDE: "I can protect my peace, value genuine connections and let my future unfold one step at a time.",
      BDF: "I can choose peaceful relationships, protect my energy and still say yes to life's adventures.",
      BEF: "I can slow down, enjoy the present and trust that clarity will come along the way.",
      CDE: "I can build a meaningful future through consistent effort and connections that keep me grounded.",
      CDF: "I can stay committed to my growth without forgetting to laugh, explore and live.",
      CEF: "I can work toward my future while staying curious about all the unexpected things life can offer.",
      DEF: "I can build a future I love with people who matter, while making memories along the way.",
      ABCD: "I can believe in myself, protect my peace, stay consistent and allow genuine connections into my life.",
      ABCE: "I can grow with confidence, move peacefully and build my future one intentional step at a time.",
      ABCF: "I can trust myself, stay grounded, make progress and enjoy the little adventures along the way.",
      ABDE: "I can be at peace with myself, trust my direction and build relationships where I truly belong.",
      ABDF: "I can believe in myself without rushing, surround myself with good people and enjoy my journey.",
      ABEF: "I can trust the journey, protect my peace, believe in myself and embrace the unexpected.",
      ACDE: "I can grow with confidence, stay committed, value genuine connections and move toward my future with intention.",
      ACDF: "I can build confidence through action, nurture meaningful connections and make room for adventure.",
      ACEF: "I can trust my abilities, pursue my goals and keep my life open to exciting possibilities.",
      ADEF: "I can believe in myself, find my people and explore my future without needing every answer.",
      BCDE: "I can create a peaceful life through consistent effort, genuine connections and patient decisions.",
      BCDF: "I can stay grounded, keep growing, connect with others and enjoy the process of living.",
      BCEF: "I can find peace in the present, make steady progress and stay open to unexpected opportunities.",
      BDEF: "I can protect my peace, choose genuine connections and trust myself as I explore what's next.",
      CDEF: "I can build the future I want, stay connected to what matters and enjoy the adventure of becoming.",
      ABCDE: "I can trust myself, stay peaceful, keep showing up, value my people and take the next step toward my future.",
      ABCDF: "I can believe in myself, protect my peace, stay consistent, connect deeply and make room for joy.",
      ABCEF: "I can trust myself, move gently, find my direction, stay connected and embrace the adventures ahead.",
      ABDEF: "I can believe in who I am, protect my peace, find genuine connections, trust my path and enjoy the journey.",
      ACDEF: "I can grow with confidence, stay disciplined, value my people, pursue my future and make life an adventure.",
      BCDEF: "I can move at my own pace, stay consistent, nurture meaningful connections, find direction and make space for joy.",
      ABCDEF: "I don't have to choose between becoming better, feeling peaceful, finding my people and enjoying life. I can make room for all of it, one step at a time.",
    },
    getAffirmation(selectedOptions) {
      const key = [...selectedOptions].filter((index) => index >= 0 && index < 6).sort((first, second) => first - second).map((index) => "ABCDEF"[index]).join("") || "ABCDEF";
      return this.affirmations[key] || this.affirmations.ABCDEF;
    },
    prepareQuestions(data) {
      data.questions.forEach((question, index) => {
        if (addedOptions[index]) {
          question.options.push(addedOptions[index]);
          question.weights.push([1, 1, 1, 1, 1, 1]);
        }
        while (question.weights.length < question.options.length) {
          question.weights.push([1, 1, 1, 1, 1, 1]);
        }
      });
    },
    calculate(data, dimensions, answers) {
      const sums = Object.fromEntries(dimensions.map((dimension) => [dimension, 0]));
      const counts = Object.fromEntries(dimensions.map((dimension) => [dimension, 0]));

      data.questions.forEach((question, questionIndex) => {
        const selected = answers[questionIndex];
        if (!selected.size) return;

        const averages = Object.fromEntries(dimensions.map((dimension) => [dimension, 0]));
        selected.forEach((optionIndex) => {
          const weights = question.weights[optionIndex];
          if (!weights) return;
          dimensions.forEach((dimension, dimensionIndex) => {
            averages[dimension] += weights[dimensionIndex] || 0;
          });
        });

        dimensions.forEach((dimension) => {
          averages[dimension] /= selected.size;
          if (averages[dimension] > 0) {
            sums[dimension] += averages[dimension];
            counts[dimension] += 1;
          }
        });
      });

      const scores = Object.fromEntries(dimensions.map((dimension) => [
        dimension,
        counts[dimension] ? Math.round((sums[dimension] / counts[dimension]) / 3 * 100) : 0,
      ]));

      const ranked = data.archetypes.map((archetype) => {
        const profile = archetype.p || [];
        const distance = Math.sqrt(dimensions.reduce((total, dimension, index) => (
          total + (scores[dimension] - (profile[index] || 0)) ** 2
        ), 0));
        return { ...archetype, dist: distance };
      }).sort((first, second) => first.dist - second.dist);

      return { scores, ranked };
    },
  };
})();
