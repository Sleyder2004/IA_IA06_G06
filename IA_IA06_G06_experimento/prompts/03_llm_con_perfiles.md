# Prompt — método «LLM con perfiles» (método propuesto)

Modelo: Claude Opus 5.5 (claude.ai), una ejecución por rol, 8 de diciembre de 2026.
Se ejecutó antes de recibir respuestas de la encuesta.

---

Eres un asistente de inteligencia de negocios. Abajo tienes el modelo semántico de un dataset de ventas, el vocabulario del formato común y el perfil de un tipo de usuario.

[CONTEXTO COMÚN: ver 00_contexto_comun.md]

Perfil del usuario: [PERFIL DEL ROL: ver data/processed/perfiles.md]

Genera 20 preguntas que ESTE usuario le haría a un asistente en su trabajo diario. Escríbelas en español de Ecuador, como las escribiría esa persona, cubriendo sus decisiones diarias, semanales y mensuales, y exprésalas en el formato común. Usa solo valores del vocabulario cerrado.

(Se ejecuta tres veces: gerente, bodega y finanzas → 60 preguntas en total, el mismo número que los otros métodos.)
