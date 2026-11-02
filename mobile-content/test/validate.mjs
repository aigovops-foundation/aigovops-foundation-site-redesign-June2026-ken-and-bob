#!/usr/bin/env node
import { readFileSync, existsSync, readdirSync } from "node:fs";
import { dirname, basename, extname, resolve, sep } from "node:path";
import { fileURLToPath } from "node:url";
import vm from "node:vm";
import { isDeepStrictEqual } from "node:util";
import syncEngine from "../../scripts/sync-engine.js";

const SCRIPT_DIR = dirname(fileURLToPath(import.meta.url));
const CONTENT_DIR = resolve(SCRIPT_DIR, "..");
const ROOT = resolve(CONTENT_DIR, "..");
const SCHEMA_DIR = resolve(CONTENT_DIR, "schema");
let passed = 0;
let failed = 0;

function section(title) {
  console.log(`\n${title}`);
}

function check(condition, message) {
  if (condition) {
    passed++;
    console.log(`  ✅  ${message}`);
  } else {
    failed++;
    console.log(`  ❌  ${message}`);
  }
}

const ALLOWED_KEYWORDS = new Set([
  "$schema", "$id", "title", "description", "$defs", "$ref", "type",
  "required", "properties", "additionalProperties", "enum", "const",
  "pattern", "minLength", "maxLength", "items", "minItems", "maxItems",
  "minimum", "maximum"
]);
const TYPES = new Set(["object", "array", "string", "number", "integer", "boolean", "null"]);

function assertSupportedSchema(schema, label) {
  if (!schema || typeof schema !== "object" || Array.isArray(schema)) {
    throw new Error(`${label}: schema nodes must be objects`);
  }
  for (const key of Object.keys(schema)) {
    if (!ALLOWED_KEYWORDS.has(key)) throw new Error(`${label}: unsupported schema keyword "${key}"`);
  }
  if (schema.type !== undefined) {
    const types = Array.isArray(schema.type) ? schema.type : [schema.type];
    for (const type of types) {
      if (!TYPES.has(type)) throw new Error(`${label}: unsupported type "${type}"`);
    }
  }
  if (schema.pattern !== undefined) {
    try {
      new RegExp(schema.pattern);
    } catch (error) {
      throw new Error(`${label}: invalid pattern: ${error.message}`);
    }
  }
  if (schema.additionalProperties !== undefined && schema.additionalProperties !== false) {
    throw new Error(`${label}: only additionalProperties:false is supported`);
  }
  if (schema.properties !== undefined) {
    for (const [key, child] of Object.entries(schema.properties)) {
      assertSupportedSchema(child, `${label}/properties/${key}`);
    }
  }
  if (schema.items !== undefined) assertSupportedSchema(schema.items, `${label}/items`);
  if (schema.$defs !== undefined) {
    for (const [key, child] of Object.entries(schema.$defs)) {
      assertSupportedSchema(child, `${label}/$defs/${key}`);
    }
  }
}

function pointerTarget(root, pointer, label) {
  if (!pointer.startsWith("#/")) throw new Error(`${label}: only JSON Pointer fragment refs are supported`);
  let target = root;
  for (const rawPart of pointer.slice(2).split("/")) {
    const part = rawPart.replace(/~1/g, "/").replace(/~0/g, "~");
    if (target === null || typeof target !== "object" || !(part in target)) {
      throw new Error(`${label}: unresolved reference "${pointer}"`);
    }
    target = target[part];
  }
  return target;
}

function resolveReference(reference, schemaFile) {
  const hash = reference.indexOf("#");
  const filePart = hash === -1 ? reference : reference.slice(0, hash);
  const fragment = hash === -1 ? "" : reference.slice(hash);
  const targetFile = filePart ? resolve(dirname(schemaFile), filePart) : schemaFile;
  const root = JSON.parse(readFileSync(targetFile, "utf8"));
  if (!fragment) return { schema: root, file: targetFile };
  return { schema: pointerTarget(root, fragment, reference), file: targetFile };
}

function typeMatches(value, type) {
  switch (type) {
    case "object": return value !== null && typeof value === "object" && !Array.isArray(value);
    case "array": return Array.isArray(value);
    case "string": return typeof value === "string";
    case "number": return typeof value === "number" && Number.isFinite(value);
    case "integer": return typeof value === "number" && Number.isInteger(value);
    case "boolean": return typeof value === "boolean";
    case "null": return value === null;
    default: return false;
  }
}

function validateInstance(value, schema, schemaFile, instancePath = "$", errors = [], refStack = new Set()) {
  if (schema.$ref !== undefined) {
    const resolved = resolveReference(schema.$ref, schemaFile);
    const refKey = `${resolved.file}#${schema.$ref.split("#")[1] || ""}`;
    if (refStack.has(refKey)) throw new Error(`Circular $ref is not supported: ${schema.$ref}`);
    const nextStack = new Set(refStack);
    nextStack.add(refKey);
    validateInstance(value, resolved.schema, resolved.file, instancePath, errors, nextStack);
  }

  if (schema.type !== undefined) {
    const types = Array.isArray(schema.type) ? schema.type : [schema.type];
    if (!types.some((type) => typeMatches(value, type))) {
      errors.push(`${instancePath}: expected type ${types.join(" or ")}`);
      return errors;
    }
  }

  if (schema.const !== undefined && !isDeepStrictEqual(value, schema.const)) {
    errors.push(`${instancePath}: value does not equal const ${JSON.stringify(schema.const)}`);
  }
  if (schema.enum !== undefined && !schema.enum.some((item) => isDeepStrictEqual(item, value))) {
    errors.push(`${instancePath}: value is not one of enum ${JSON.stringify(schema.enum)}`);
  }
  if (typeof value === "string") {
    const length = Array.from(value).length;
    if (schema.minLength !== undefined && length < schema.minLength) {
      errors.push(`${instancePath}: string length ${length} is below minLength ${schema.minLength}`);
    }
    if (schema.maxLength !== undefined && length > schema.maxLength) {
      errors.push(`${instancePath}: string length ${length} exceeds maxLength ${schema.maxLength}`);
    }
    if (schema.pattern !== undefined && !new RegExp(schema.pattern).test(value)) {
      errors.push(`${instancePath}: string does not match pattern ${JSON.stringify(schema.pattern)}`);
    }
  }
  if (typeof value === "number") {
    if (schema.minimum !== undefined && value < schema.minimum) {
      errors.push(`${instancePath}: number ${value} is below minimum ${schema.minimum}`);
    }
    if (schema.maximum !== undefined && value > schema.maximum) {
      errors.push(`${instancePath}: number ${value} exceeds maximum ${schema.maximum}`);
    }
  }
  if (Array.isArray(value)) {
    if (schema.minItems !== undefined && value.length < schema.minItems) {
      errors.push(`${instancePath}: array length ${value.length} is below minItems ${schema.minItems}`);
    }
    if (schema.maxItems !== undefined && value.length > schema.maxItems) {
      errors.push(`${instancePath}: array length ${value.length} exceeds maxItems ${schema.maxItems}`);
    }
    if (schema.items !== undefined) {
      value.forEach((item, index) => validateInstance(item, schema.items, schemaFile, `${instancePath}[${index}]`, errors, refStack));
    }
  }
  if (value !== null && typeof value === "object" && !Array.isArray(value)) {
    if (schema.required !== undefined) {
      for (const key of schema.required) {
        if (!Object.hasOwn(value, key)) errors.push(`${instancePath}: missing required property ${JSON.stringify(key)}`);
      }
    }
    if (schema.additionalProperties === false) {
      for (const key of Object.keys(value)) {
        if (!Object.hasOwn(schema.properties || {}, key)) {
          errors.push(`${instancePath}.${key}: additional property is not allowed`);
        }
      }
    }
    for (const [key, childSchema] of Object.entries(schema.properties || {})) {
      if (Object.hasOwn(value, key)) {
        validateInstance(value[key], childSchema, schemaFile, `${instancePath}.${key}`, errors, refStack);
      }
    }
  }
  return errors;
}

function schemaAt(schema, path) {
  return path.split(".").reduce((value, key) => value?.[key], schema);
}

function runSchemaSelfTests(schemas) {
  section("[1] Mini JSON Schema validator self-tests");
  const targetedTests = {
    "case.schema.json": {
      path: "$defs.pendingReview.properties.contentReviewer",
      value: "A reviewer",
      expected: "expected type null",
      name: "case review.contentReviewer rejects non-null"
    },
    "club-kit.schema.json": {
      path: "properties.offline",
      value: false,
      expected: "does not equal const",
      name: "club-kit offline:false rejects non-offline content"
    },
    "manifest.schema.json": {
      path: "properties.remoteFetch",
      value: true,
      expected: "does not equal const",
      name: "manifest remoteFetch:true rejects remote fetching"
    },
    "pilot-feedback.schema.json": {
      path: "properties.participantCode",
      value: "P11",
      expected: "does not match pattern",
      name: "pilot participantCode P11 rejects out-of-range codes"
    },
    "sources.schema.json": {
      path: "properties.sources.items.properties.copiedText",
      value: true,
      expected: "does not equal const",
      name: "sources copiedText:true rejects copied source text"
    }
  };

  for (const [file, schema] of schemas) {
    const rootFile = resolve(SCHEMA_DIR, file);
    const rootTests = [
      ["missing required fields", {}, "missing required property"],
      ["wrong root type", null, "expected type"],
      ["extra root property", { unexpected: true }, "additional property"]
    ];
    for (const [label, value, expected] of rootTests) {
      const errors = validateInstance(value, schema, rootFile);
      check(errors.some((error) => error.includes(expected)), `${file}: self-test rejects ${label}`);
    }
    const targeted = targetedTests[file];
    if (targeted) {
      const targetSchema = schemaAt(schema, targeted.path);
      const errors = validateInstance(targeted.value, targetSchema, rootFile);
      check(errors.some((error) => error.includes(targeted.expected)), `${file}: self-test ${targeted.name}`);
    }

    const unknownKeywordSchema = { ...schema, unevaluatedProperties: false };
    let threw = false;
    try {
      assertSupportedSchema(unknownKeywordSchema, file);
    } catch {
      threw = true;
    }
    check(threw, `${file}: self-test throws on an unenforced keyword`);
  }
}

function loadRules() {
  syncEngine.check();
  const vendor = resolve(ROOT, "js/vendor/community-ai-guide-engine");
  const lock = JSON.parse(readFileSync(resolve(vendor, "engine.lock.json"), "utf8"));
  const context = {};
  vm.createContext(context);
  vm.runInContext(
    readFileSync(resolve(vendor, "community-ai-guide-engine.js"), "utf8"),
    context,
    { timeout: 1000 }
  );
  const engine = context.CommunityAIGuideEngine;
  if (!engine?.rotary || engine.ENGINE_VERSION !== lock.version) {
    throw new Error("pinned browser engine API or version does not match its lock");
  }
  return engine.rotary;
}

function safeContentPath(relativePath) {
  const file = resolve(CONTENT_DIR, relativePath);
  if (file !== CONTENT_DIR && !file.startsWith(CONTENT_DIR + sep)) {
    throw new Error(`path escapes mobile-content/: ${relativePath}`);
  }
  return file;
}

function loadJson(relativePath) {
  let file;
  try {
    file = safeContentPath(relativePath);
  } catch (error) {
    check(false, error.message);
    return { ok: false };
  }
  if (!existsSync(file)) {
    check(false, `mobile-content/${relativePath} exists`);
    return { ok: false };
  }
  try {
    const value = JSON.parse(readFileSync(file, "utf8"));
    check(true, `mobile-content/${relativePath} exists and is valid JSON`);
    return { ok: true, value, file };
  } catch (error) {
    check(false, `mobile-content/${relativePath} is valid JSON (${error.message})`);
    return { ok: false, file };
  }
}

function validateDocument(label, loaded, schemaName, schemas) {
  if (!loaded?.ok) return;
  const schema = schemas.get(schemaName);
  if (!schema) return;
  const schemaPath = resolve(SCHEMA_DIR, schemaName);
  let errors;
  try {
    errors = validateInstance(loaded.value, schema, schemaPath);
  } catch (error) {
    check(false, `${label} schema validation ran (${error.message})`);
    return;
  }
  check(errors.length === 0, `${label} conforms to ${schemaName}${errors.length ? `: ${errors.join("; ")}` : ""}`);
}

function rulesetMatches(value, ruleset, label) {
  const matches = value?.ruleset?.id === ruleset.RULESET.id && value?.ruleset?.version === ruleset.RULESET.version;
  check(matches, `${label} ruleset matches checker ${ruleset.RULESET.id} v${ruleset.RULESET.version}`);
}

function listIds(values) {
  return new Set(values.map((item) => item[0]));
}

function checkSelections(selections, label, rules) {
  const outcomeLabel = `${label.caseId} outcome ${label.index}`;
  const taskIds = listIds(rules.TASKS);
  const inputIds = new Set(rules.INPUT_GROUPS.flatMap((group) => group[1].map((item) => item[0])));
  const webIds = listIds(rules.WEB);
  const toolIds = listIds(rules.TOOLS);
  const meetKindIds = listIds(rules.MEET_KIND);
  const meetSensIds = listIds(rules.MEET_SENS);
  const meetAgreeIds = listIds(rules.MEET_AGREE);
  const botIds = listIds(rules.BOT_NAME);
  const problems = [];

  if (!taskIds.has(selections?.task)) problems.push("task is not a TASKS id");
  const inputs = selections?.inputs ?? [];
  if (!Array.isArray(inputs)) {
    problems.push("inputs is not an array");
  } else {
    const seen = new Set();
    for (const input of inputs) {
      if (!inputIds.has(input)) problems.push(`input ${JSON.stringify(input)} is not an INPUT_GROUPS id`);
      if (seen.has(input)) problems.push(`duplicate input ${JSON.stringify(input)}`);
      seen.add(input);
    }
  }

  const perm = selections?.perm ?? {};
  if (!perm || typeof perm !== "object" || Array.isArray(perm)) {
    problems.push("perm is not an object");
  } else {
    for (const [key, value] of Object.entries(perm)) {
      const allowed = rules.PERM_ASK[key]?.[1]?.map((item) => item[0]) || [];
      if (!rules.PERSONAL.includes(key)) problems.push(`permission key ${JSON.stringify(key)} is not PERSONAL`);
      if (!Array.isArray(inputs) || !inputs.includes(key)) problems.push(`permission key ${JSON.stringify(key)} is not selected in inputs`);
      if (!allowed.includes(value)) problems.push(`permission value ${JSON.stringify(value)} is invalid for ${key}`);
    }
  }

  if (selections?.web !== undefined && selections.web !== null) {
    if (!webIds.has(selections.web)) problems.push(`web ${JSON.stringify(selections.web)} is not a WEB id`);
    if (!Array.isArray(inputs) || !inputs.includes("web")) problems.push("web is selected without the web input");
  }
  if (selections?.meet !== undefined) {
    for (const [key, allowed] of [["kind", meetKindIds], ["sens", meetSensIds], ["agree", meetAgreeIds]]) {
      if (selections.meet?.[key] !== undefined && selections.meet[key] !== null && !allowed.has(selections.meet[key])) {
        problems.push(`meet.${key} ${JSON.stringify(selections.meet[key])} is invalid`);
      }
    }
  }
  if (selections?.bot !== undefined && selections.bot !== null && !botIds.has(selections.bot)) {
    problems.push(`bot ${JSON.stringify(selections.bot)} is not a BOT_NAME id`);
  }
  if (selections?.tool !== undefined && selections.tool !== null && !toolIds.has(selections.tool)) {
    problems.push(`tool ${JSON.stringify(selections.tool)} is not a TOOLS id`);
  }
  check(problems.length === 0, `${outcomeLabel} selections use checker vocabulary${problems.length ? `: ${problems.join("; ")}` : ""}`);

  try {
    const state = rules.blankState();
    Object.assign(state, selections);
    state.inputs = Array.isArray(inputs) ? [...inputs] : inputs;
    state.perm = { ...(perm && typeof perm === "object" && !Array.isArray(perm) ? perm : {}) };
    state.meet = Object.assign({ kind: null, sens: null, agree: null }, selections?.meet || {});
    const result = rules.evaluate(state);
    const levelMatch = result.level === label.expectedLevel;
    const wordMatch = result.word === label.expectedWord;
    check(levelMatch, `${outcomeLabel} level is ${label.expectedLevel} (got ${result.level})`);
    check(wordMatch, `${outcomeLabel} word is ${label.expectedWord} (got ${result.word})`);
    const verdictWord = rules.V[label.expectedLevel]?.[0];
    check(verdictWord === label.expectedWord, `${outcomeLabel} expected word matches V[${label.expectedLevel}]`);
  } catch (error) {
    check(false, `${outcomeLabel} evaluates (${error.message})`);
  }
}

function collectText(value, path = "$", insideSelections = false, output = []) {
  if (typeof value === "string") {
    if (!insideSelections) output.push({ text: value, path });
    return output;
  }
  if (Array.isArray(value)) {
    value.forEach((item, index) => collectText(item, `${path}[${index}]`, insideSelections, output));
  } else if (value && typeof value === "object") {
    for (const [key, child] of Object.entries(value)) {
      collectText(child, `${path}.${key}`, insideSelections || key === "selections", output);
    }
  }
  return output;
}

function findKeys(value, forbidden, path = "$", found = []) {
  if (!value || typeof value !== "object") return found;
  if (Array.isArray(value)) {
    value.forEach((item, index) => findKeys(item, forbidden, `${path}[${index}]`, found));
  } else {
    for (const [key, child] of Object.entries(value)) {
      if (forbidden.has(key.toLowerCase())) found.push(`${path}.${key}`);
      findKeys(child, forbidden, `${path}.${key}`, found);
    }
  }
  return found;
}

function runSemanticChecks(manifest, caseEntries, kit, sourcesDoc, pilot, rules) {
  section("[3] Semantic checks");
  rulesetMatches(manifest, rules, "manifest");
  for (const entry of caseEntries) rulesetMatches(entry.value, rules, `case ${entry.value?.id || entry.path}`);
  if (kit) rulesetMatches(kit, rules, "club-kit");

  const caseDocs = caseEntries.map((entry) => entry.value).filter(Boolean);
  const caseIds = caseDocs.map((item) => item.id).filter((id) => typeof id === "string");
  const caseIdSet = new Set(caseIds);
  check(caseEntries.length === 6 && manifest?.cases?.length === 6, "exactly 6 manifest cases are loaded");
  check(caseIds.length === new Set(caseIds).size, "case ids are unique");
  const orders = caseDocs.map((item) => item.order).sort((a, b) => a - b);
  check(isDeepStrictEqual(orders, [1, 2, 3, 4, 5, 6]), "case order values are exactly 1..6");
  for (const entry of caseEntries) {
    const stem = basename(entry.path, extname(entry.path));
    check(entry.value?.id === stem, `case ${entry.path} id matches filename stem (${stem})`);
  }

  const allLevels = new Set();
  for (const item of caseDocs) {
    const checker = item.checkerEntry || {};
    const taskIds = listIds(rules.TASKS);
    check(taskIds.has(checker.task), `case ${item.id} checkerEntry.task is a TASKS id`);
    check(checker.meetKind === undefined || checker.task === "notes", `case ${item.id} checkerEntry.meetKind appears only for notes`);
    const keys = Object.keys(checker);
    const allowedKeys = new Set(["task", "meetKind", "prompt"]);
    check(keys.every((key) => allowedKeys.has(key)), `case ${item.id} checkerEntry has no prefilled safety answers`);

    const outcomes = Array.isArray(item.outcomes) ? item.outcomes : [];
    for (let index = 0; index < outcomes.length; index++) {
      const outcome = outcomes[index];
      allLevels.add(outcome.expectedLevel);
      checkSelections(outcome.selections, {
        caseId: item.id,
        index: index + 1,
        expectedLevel: outcome.expectedLevel,
        expectedWord: outcome.expectedWord
      }, rules);
    }
    check(outcomes.some((outcome) => outcome.expectedLevel !== "proceed"), `case ${item.id} includes a non-proceed boundary`);
  }
  check(["proceed", "change", "ask", "dont"].every((level) => allLevels.has(level)), "outcomes cover proceed, change, ask, and dont");

  const sourceList = Array.isArray(sourcesDoc?.sources) ? sourcesDoc.sources : [];
  const sourceIds = new Set(sourceList.map((source) => source?.id));
  const missingSourceRefs = [];
  for (const item of caseDocs) {
    for (const sourceId of item.sourceIds || []) {
      if (!sourceIds.has(sourceId)) missingSourceRefs.push(`${item.id}.sourceIds: ${sourceId}`);
    }
    for (const [index, point] of (item.lesson?.keyPoints || []).entries()) {
      for (const sourceId of point.sourceIds || []) {
        if (!sourceIds.has(sourceId)) missingSourceRefs.push(`${item.id}.lesson.keyPoints[${index}].sourceIds: ${sourceId}`);
      }
    }
  }
  check(missingSourceRefs.length === 0, `all case sourceIds exist in sources.json${missingSourceRefs.length ? `: ${missingSourceRefs.join("; ")}` : ""}`);
  const unreachableSources = sourceList
    .filter((source) => source.urlStatus === "reachable" && !(typeof source.url === "string" && source.url.startsWith("https://")))
    .map((source) => source.id);
  check(unreachableSources.length === 0, `reachable sources have non-null https URLs${unreachableSources.length ? `: ${unreachableSources.join(", ")}` : ""}`);

  if (kit) {
    const steps = Array.isArray(kit.steps) ? kit.steps : [];
    const kitCaseIds = [kit.checkerExercise?.caseId, ...steps.map((step) => step?.caseId)]
      .filter((id) => id !== undefined);
    const missingKitCases = kitCaseIds.filter((id) => !caseIdSet.has(id));
    check(missingKitCases.length === 0, `club-kit case references exist${missingKitCases.length ? `: ${missingKitCases.join(", ")}` : ""}`);
    const minutes = steps.reduce((sum, step) => sum + (typeof step?.minutes === "number" ? step.minutes : 0), 0);
    check(minutes === kit.durationMinutes, `club-kit step minutes sum to durationMinutes (${minutes} / ${kit.durationMinutes})`);
    const recapLines = Array.isArray(kit.recap?.lines) ? kit.recap.lines : [];
    const recapText = recapLines.join("\n");
    check(/not Rotary approval/i.test(recapText), "club-kit recap says “not Rotary approval”");
    const placeholders = Array.isArray(kit.recap?.placeholders) ? kit.recap.placeholders : [];
    const missingPlaceholders = placeholders.filter((placeholder) => !recapText.includes(placeholder));
    check(missingPlaceholders.length === 0, `club-kit recap includes every listed placeholder${missingPlaceholders.length ? `: ${missingPlaceholders.join(", ")}` : ""}`);
    const allowedPlaceholders = new Set(["{date}", "{rulesetId}", "{rulesetVersion}"]);
    const badPlaceholders = [...recapText.matchAll(/\{[^{}]+\}/g)].map((match) => match[0]).filter((item) => !allowedPlaceholders.has(item));
    check(badPlaceholders.length === 0, `club-kit recap has no unapproved placeholders${badPlaceholders.length ? `: ${[...new Set(badPlaceholders)].join(", ")}` : ""}`);
  }

  const texts = [
    ...caseDocs.flatMap((item) => collectText(item, `case:${item.id}`)),
    ...(kit ? collectText(kit, "club-kit") : [])
  ];
  const wordingPatterns = [
    ["good to go", /good to go/i],
    ["certification claim", /certif/i],
    ["Rotary approval or endorsement claim", /approved by Rotary|Rotary-approved|endorsed by Rotary/i],
    ["streak", /streak/i],
    ["score", /\bscore\b/i],
    ["compliance score", /compliance score/i],
    ["http:// URL", /http:\/\/\S+/i]
  ];
  const wordingIssues = [];
  for (const { text, path } of texts) {
    for (const [name, pattern] of wordingPatterns) {
      if (!pattern.test(text)) continue;
      if (name === "certification claim" && /\bnot\b|isn't|no /i.test(text)) continue;
      wordingIssues.push(`${path} (${name})`);
    }
  }
  check(wordingIssues.length === 0, `case and club-kit wording guards pass${wordingIssues.length ? `: ${wordingIssues.slice(0, 12).join("; ")}` : ""}`);

  const allowedEmails = new Set(["rotarysupportcenter@rotary.org"]);
  const contactIssues = [];
  for (const { text, path } of texts) {
    const emails = text.match(/\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b/gi) || [];
    for (const email of emails) {
      if (!allowedEmails.has(email.toLowerCase())) contactIssues.push(`${path} (${email})`);
    }
    if (/\+?\d[\d ().-]{8,}\d/.test(text)) contactIssues.push(`${path} (phone-number-like text)`);
  }
  check(contactIssues.length === 0, `case and club-kit text contains no unapproved email or phone number${contactIssues.length ? `: ${contactIssues.slice(0, 12).join("; ")}` : ""}`);

  if (pilot) {
    check(typeof pilot.participantCode === "string" && /^P(0[1-9]|10)$/.test(pilot.participantCode), "pilot participantCode matches P01–P10");
    const forbiddenKeys = findKeys(pilot, new Set(["name", "email", "phone", "club"]));
    check(forbiddenKeys.length === 0, `pilot example has no name/email/phone/club keys${forbiddenKeys.length ? `: ${forbiddenKeys.join(", ")}` : ""}`);
  }
}

function main() {
  section("[0] Load schemas and checker rules");
  const schemas = new Map();
  const expectedSchemaFiles = [
    "case.schema.json", "club-kit.schema.json", "sources.schema.json",
    "manifest.schema.json", "pilot-feedback.schema.json"
  ];
  let schemaFiles = [];
  try {
    schemaFiles = readdirSync(SCHEMA_DIR).filter((file) => file.endsWith(".json")).sort();
    check(expectedSchemaFiles.every((file) => schemaFiles.includes(file)), "all five content schemas are present");
  } catch (error) {
    check(false, `schema directory can be read (${error.message})`);
  }
  for (const file of expectedSchemaFiles.filter((item) => !schemaFiles.includes(item))) {
    check(false, `${file} exists in mobile-content/schema`);
  }
  for (const file of schemaFiles) {
    const filePath = resolve(SCHEMA_DIR, file);
    try {
      const schema = JSON.parse(readFileSync(filePath, "utf8"));
      assertSupportedSchema(schema, file);
      schemas.set(file, schema);
      check(true, `${file} loads with only enforced keywords`);
    } catch (error) {
      check(false, `${file} loads with only enforced keywords (${error.message})`);
    }
  }
  let rules;
  try {
    rules = loadRules();
    check(true, `checker rules load read-only (${rules.RULESET.id} v${rules.RULESET.version})`);
  } catch (error) {
    check(false, `checker rules load read-only (${error.message})`);
  }
  runSchemaSelfTests(schemas);

  section("[2] Load content files");
  const manifestFile = loadJson("manifest.json");
  const clubKitFile = loadJson("club-kit.json");
  const sourcesFile = loadJson("sources.json");
  const pilotFile = loadJson("examples/pilot-feedback.synthetic.json");
  const manifest = manifestFile.ok ? manifestFile.value : null;
  const kit = clubKitFile.ok ? clubKitFile.value : null;
  const sourcesDoc = sourcesFile.ok ? sourcesFile.value : null;
  const pilot = pilotFile.ok ? pilotFile.value : null;
  validateDocument("manifest.json", manifestFile, "manifest.schema.json", schemas);
  validateDocument("club-kit.json", clubKitFile, "club-kit.schema.json", schemas);
  validateDocument("sources.json", sourcesFile, "sources.schema.json", schemas);
  validateDocument("examples/pilot-feedback.synthetic.json", pilotFile, "pilot-feedback.schema.json", schemas);

  const caseEntries = [];
  if (Array.isArray(manifest?.cases)) {
    for (const relativePath of manifest.cases) {
      const loaded = loadJson(relativePath);
      if (loaded.ok) {
        caseEntries.push({ path: relativePath, value: loaded.value });
        validateDocument(relativePath, loaded, "case.schema.json", schemas);
      }
    }
  } else {
    check(false, "manifest.cases lists the six case paths");
  }

  if (rules && manifest) {
    runSemanticChecks(manifest, caseEntries, kit, sourcesDoc, pilot, rules);
  } else {
    section("[3] Semantic checks");
    check(false, "semantic checks have a loaded manifest and checker rules");
  }

  console.log(`\n${passed} passed, ${failed} failed`);
  if (failed > 0) process.exitCode = 1;
}

main();
