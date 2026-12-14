const fs = require('fs');
const path = require('path');

const transFile = fs.readFileSync(path.join(__dirname, '../src/services/translations.js'), 'utf8');

// Extract translations object
const matchEn = transFile.indexOf('English: {');
const matchTa = transFile.indexOf('Tamil: {');
const matchSi = transFile.indexOf('Sinhala: {');

if (matchEn === -1 || matchTa === -1 || matchSi === -1) {
  console.error("Could not find all 3 language blocks in translations.js");
  process.exit(1);
}

// Dynamically import translations using esm / module eval
import('../src/services/translations.js').then((mod) => {
  const { translations } = mod;
  const enKeys = Object.keys(translations.English);
  const taKeys = Object.keys(translations.Tamil);
  const siKeys = Object.keys(translations.Sinhala);

  console.log(`English keys count: ${enKeys.length}`);
  console.log(`Tamil keys count:   ${taKeys.length}`);
  console.log(`Sinhala keys count: ${siKeys.length}`);

  let missingInTa = enKeys.filter(k => !(k in translations.Tamil));
  let missingInSi = enKeys.filter(k => !(k in translations.Sinhala));

  if (missingInTa.length > 0) {
    console.warn("Keys missing in Tamil:", missingInTa);
  } else {
    console.log("✅ 100% key parity between English and Tamil!");
  }

  if (missingInSi.length > 0) {
    console.warn("Keys missing in Sinhala:", missingInSi);
  } else {
    console.log("✅ 100% key parity between English and Sinhala!");
  }

  // Check for any empty string or undefined values
  let emptyEn = enKeys.filter(k => !translations.English[k]);
  let emptyTa = taKeys.filter(k => !translations.Tamil[k]);
  let emptySi = siKeys.filter(k => !translations.Sinhala[k]);

  if (emptyEn.length || emptyTa.length || emptySi.length) {
    console.warn("Empty keys found:", { emptyEn, emptyTa, emptySi });
    process.exit(1);
  } else {
    console.log("✅ Zero empty or undefined translation values across all 3 languages!");
  }
}).catch(err => {
  console.error("Error loading module:", err);
  process.exit(1);
});
