import sharp from 'sharp'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import {
  readdir,
  readFile,
  writeFile,
  stat,
} from 'node:fs/promises'

// Resolve project directories
const scriptDirectory = path.dirname(
  fileURLToPath(import.meta.url)
)

const projectDirectory = path.resolve(
  scriptDirectory,
  '..'
)

const sourceDirectory = path.join(
  projectDirectory,
  'src'
)

const assetsDirectory = path.join(
  sourceDirectory,
  'assets'
)

// Only these images will be optimized.
// The official PCU logo remains untouched.
const images = [
  'ai-hero',
  'liquid-chrome',
  'startup-hero',
  'hackathon-hero',
  'job-fair-hero',
]

// Source references are updated only when explicitly requested.
const applyChanges = process.argv.includes('--apply')

const optimizedImages = []

// Convert bytes into readable kilobytes
function formatSize(bytes) {
  return `${(bytes / 1000).toFixed(2)} KB`
}

// Convert a PNG image into WebP
async function optimizeImage(name) {
  const inputPath = path.join(
    assetsDirectory,
    `${name}.png`
  )

  const outputPath = path.join(
    assetsDirectory,
    `${name}.webp`
  )

  const originalFile = await stat(inputPath)

  // Preserve dimensions and transparency.
  const optimizedBuffer = await sharp(inputPath)
    .webp({
      quality: 90,
      alphaQuality: 100,
      effort: 6,
    })
    .toBuffer()

  // Keep the PNG if optimization provides no benefit.
  if (optimizedBuffer.length >= originalFile.size) {
    console.log(`Skipped: ${name}`)
    return
  }

  await writeFile(outputPath, optimizedBuffer)

  const savedPercentage = (
    (1 - optimizedBuffer.length / originalFile.size) * 100
  ).toFixed(1)

  console.log(`\n${name}`)
  console.log(`Original: ${formatSize(originalFile.size)}`)
  console.log(`Optimized: ${formatSize(optimizedBuffer.length)}`)
  console.log(`Reduction: ${savedPercentage}%`)

  optimizedImages.push(name)
}

// Update image references inside React and CSS files.
async function updateReferences(directory) {
  const entries = await readdir(directory, {
    withFileTypes: true,
  })

  for (const entry of entries) {
    const filePath = path.join(directory, entry.name)

    if (entry.isDirectory()) {
      await updateReferences(filePath)
      continue
    }

    const extension = path.extname(entry.name)

    if (!['.tsx', '.ts', '.jsx', '.js', '.css'].includes(extension)) {
      continue
    }

    const originalContent = await readFile(filePath, 'utf8')

    let updatedContent = originalContent

    for (const name of optimizedImages) {
      updatedContent = updatedContent.replaceAll(
        `assets/${name}.png`,
        `assets/${name}.webp`
      )
    }

    // Save only files whose references have changed.
    if (updatedContent !== originalContent) {
      await writeFile(filePath, updatedContent, 'utf8')

      console.log(
        `Updated: ${path.relative(projectDirectory, filePath)}`
      )
    }
  }
}

// Main optimization workflow
async function main() {
  console.log('Starting TechVenture asset optimization...')

  for (const image of images) {
    await optimizeImage(image)
  }

  if (applyChanges) {
    console.log('\nUpdating image references...')

    await updateReferences(sourceDirectory)
  } else {
    console.log('\nWebP images generated.')
    console.log('Review the images before applying changes.')
  }

  console.log('\nOriginal PNG images have been preserved.')
}

main().catch((error) => {
  console.error('Asset optimization failed:', error.message)
  process.exitCode = 1
})