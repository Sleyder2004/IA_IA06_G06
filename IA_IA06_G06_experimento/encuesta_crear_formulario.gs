/**
 * Crea el formulario de la encuesta del proyecto IA6 (KORI) en Google Forms.
 * Uso: script.google.com → Nuevo proyecto → pegar todo → Guardar → Ejecutar "crearFormularioIA6".
 * Al terminar, abre "Registro de ejecución" para copiar el link público y el de edición.
 */
function crearFormularioIA6() {
  var form = FormApp.create('Encuesta: ¿Qué le preguntaría a un asistente sobre su negocio?');

  form.setDescription(
    'Somos estudiantes de Ingeniería en Ciencias de la Computación de la Universidad del Azuay. ' +
    'Para el proyecto final de Inteligencia Artificial necesitamos conocer qué preguntas hacen, en su día a día, ' +
    'las personas que trabajan en gerencia, bodega o finanzas.\n\n' +
    'Toma unos 5 minutos. Es anónima: no pedimos su nombre, correo ni el nombre de su empresa.'
  );
  form.setCollectEmail(false);
  form.setAllowResponseEdits(false);
  form.setProgressBar(true);
  form.setShowLinkToRespondAgain(false);
  form.setConfirmationMessage(
    '¡Muchas gracias por su ayuda! Si conoce a alguien que trabaje en gerencia, bodega o finanzas, ' +
    'le agradeceríamos mucho que le reenvíe esta encuesta.'
  );
  // Que cualquier persona pueda responder sin iniciar sesión (solo aplica en cuentas institucionales).
  try { form.setRequireLogin(false); } catch (e) {}

  // ---------- SECCIÓN 1: Consentimiento ----------
  var consentimiento = form.addMultipleChoiceItem()
    .setTitle('Consentimiento')
    .setHelpText(
      'Su participación es voluntaria y anónima. Sus respuestas se usarán solo con fines académicos ' +
      'y podrán aparecer, sin ningún dato personal, en el informe y el repositorio del proyecto. ' +
      '¿Acepta participar?'
    )
    .setRequired(true);

  // ---------- SECCIÓN 2: Área de trabajo ----------
  var secRol = form.addPageBreakItem().setTitle('Su área de trabajo');
  var rol = form.addMultipleChoiceItem()
    .setTitle('¿En cuál de estas áreas trabaja usted principalmente?')
    .setRequired(true);

  // ---------- SECCIÓN 3: Datos de su trabajo ----------
  var secDatos = form.addPageBreakItem().setTitle('Datos de su trabajo');

  form.addTextItem()
    .setTitle('¿Cuál es su cargo?')
    .setHelpText('Por ejemplo: dueño, administrador, jefe de bodega, contador, asistente contable.')
    .setRequired(true);

  form.addMultipleChoiceItem()
    .setTitle('¿A qué se dedica la empresa o negocio donde trabaja?')
    .setChoiceValues([
      'Comercio minorista: supermercado, minimarket o tienda de barrio',
      'Comercio minorista: ferretería o materiales de construcción',
      'Comercio minorista: farmacia',
      'Comercio minorista: ropa, calzado o tecnología',
      'Comercio minorista: otros (papelería, mercería, bazar, etc.)',
      'Comercio mayorista o distribuidora',
      'Manufactura (lácteos, muebles, cerámica, textiles, etc.)',
      'Agroindustria y exportación (banano, cacao, camarón, etc.)',
      'Restaurantes y alimentos preparados',
      'Servicios (peluquería, salud, educación, transporte, etc.)',
      'Construcción',
      'Otro'
    ])
    .setRequired(true);

  form.addMultipleChoiceItem()
    .setTitle('¿Cuántas personas trabajan en la empresa?')
    .setChoiceValues(['1 a 9', '10 a 49', '50 a 199', '200 o más'])
    .setRequired(true);

  form.addTextItem()
    .setTitle('¿Cuántos años de experiencia tiene en ese tipo de trabajo?')
    .setHelpText('Escriba solo el número (por ejemplo: 4). Si tiene menos de un año, escriba 0.')
    .setValidation(
      FormApp.createTextValidation()
        .setHelpText('Escriba un número entre 0 y 60.')
        .requireNumberBetween(0, 60)
        .build()
    )
    .setRequired(true);

  // ---------- SECCIÓN 4: Sus preguntas ----------
  form.addPageBreakItem()
    .setTitle('Sus preguntas')
    .setHelpText(
      'Imagine que tiene un asistente en la computadora al que puede preguntarle cualquier cosa ' +
      'sobre las ventas, el inventario o las cuentas de su negocio, y le responde al instante.\n\n' +
      'Escriba de 5 a 8 preguntas que usted le haría en su trabajo diario, con sus propias palabras. ' +
      'Una pregunta en cada casilla.\n\n' +
      'Por favor, no use ChatGPT ni internet: lo valioso es cómo lo preguntaría usted.'
    );

  for (var i = 1; i <= 8; i++) {
    form.addTextItem()
      .setTitle('Pregunta ' + i + (i <= 5 ? '' : ' (opcional)'))
      .setRequired(i <= 5);
  }

  // ---------- Ramificaciones ----------
  consentimiento.setChoices([
    consentimiento.createChoice('Sí, acepto', FormApp.PageNavigationType.CONTINUE),
    consentimiento.createChoice('No acepto', FormApp.PageNavigationType.SUBMIT)
  ]);

  rol.setChoices([
    rol.createChoice('Gerencia o administración', secDatos),
    rol.createChoice('Bodega, inventario o compras', secDatos),
    rol.createChoice('Finanzas o contabilidad', secDatos),
    rol.createChoice('Ninguna de las anteriores', FormApp.PageNavigationType.SUBMIT)
  ]);

  // ---------- Hoja de respuestas vinculada ----------
  var hoja = SpreadsheetApp.create('Respuestas – Encuesta IA6');
  form.setDestination(FormApp.DestinationType.SPREADSHEET, hoja.getId());

  // Dejar el formulario publicado y aceptando respuestas.
  try { form.setPublished(true); } catch (e) {}
  form.setAcceptingResponses(true);

  Logger.log('LINK PARA COMPARTIR: ' + form.getPublishedUrl());
  Logger.log('LINK PARA EDITAR:    ' + form.getEditUrl());
  Logger.log('HOJA DE RESPUESTAS:  ' + hoja.getUrl());
}
