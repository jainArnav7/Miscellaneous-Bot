"""
Trivia Game Cog for Discord Bot
Supports solo and multiplayer trivia with Colorado standards-aligned questions
"""

import discord
from discord import app_commands
from discord.ext import commands
import random
import asyncio
from typing import Dict, List
from .game_utils import create_game_embed, validate_players

# Colorado Standards-Aligned Trivia Questions (5 per category - easily expandable)
TRIVIA_QUESTIONS = {
    "General Knowledge": [
        {"q": "What is the capital of Colorado?", "a": ["Denver", "Boulder", "Colorado Springs", "Aurora"], "c": 0},
        {"q": "What year did Colorado become a state?", "a": ["1876", "1850", "1900", "1912"], "c": 0},
        {"q": "What is the highest mountain in Colorado?", "a": ["Mount Elbert", "Pikes Peak", "Longs Peak", "Mount Evans"], "c": 0},
        {"q": "What is the largest planet in our solar system?", "a": ["Jupiter", "Saturn", "Neptune", "Uranus"], "c": 0},
        {"q": "Who wrote 'Romeo and Juliet'?", "a": ["William Shakespeare", "Charles Dickens", "Jane Austen", "Mark Twain"], "c": 0},
        {"q": "What is the chemical symbol for gold?", "a": ["Au", "Ag", "Fe", "Cu"], "c": 0},
        {"q": "How many continents are there?", "a": ["7", "5", "6", "8"], "c": 0},
        {"q": "What is the smallest prime number?", "a": ["2", "1", "3", "0"], "c": 0},
        {"q": "What year did World War II end?", "a": ["1945", "1944", "1946", "1943"], "c": 0},
        {"q": "What is the speed of light?", "a": ["299,792 km/s", "150,000 km/s", "400,000 km/s", "250,000 km/s"], "c": 0},
        {"q": "Who painted the Mona Lisa?", "a": ["Leonardo da Vinci", "Michelangelo", "Raphael", "Donatello"], "c": 0},
        {"q": "What is the largest ocean?", "a": ["Pacific", "Atlantic", "Indian", "Arctic"], "c": 0},
        {"q": "How many bones are in the human body?", "a": ["206", "195", "220", "180"], "c": 0},
        {"q": "What is the capital of France?", "a": ["Paris", "London", "Berlin", "Madrid"], "c": 0},
        {"q": "Who discovered penicillin?", "a": ["Alexander Fleming", "Louis Pasteur", "Marie Curie", "Isaac Newton"], "c": 0},
        {"q": "What is the smallest country in the world?", "a": ["Vatican City", "Monaco", "San Marino", "Liechtenstein"], "c": 0},
        {"q": "How many elements are in the periodic table?", "a": ["118", "92", "100", "108"], "c": 0},
        {"q": "What is the hardest natural substance?", "a": ["Diamond", "Steel", "Titanium", "Obsidian"], "c": 0},
        {"q": "Who was the first president of the USA?", "a": ["George Washington", "Thomas Jefferson", "John Adams", "Benjamin Franklin"], "c": 0},
        {"q": "What gas do plants absorb?", "a": ["Carbon Dioxide", "Oxygen", "Nitrogen", "Helium"], "c": 0},
        {"q": "What is the largest mammal?", "a": ["Blue Whale", "Elephant", "Giraffe", "Polar Bear"], "c": 0},
        {"q": "How many seconds are in an hour?", "a": ["3600", "3000", "4000", "2400"], "c": 0},
        {"q": "What is the main ingredient in bread?", "a": ["Flour", "Sugar", "Salt", "Yeast"], "c": 0},
        {"q": "What is the freezing point of water in Celsius?", "a": ["0", "-10", "32", "100"], "c": 0},
        {"q": "Who invented the telephone?", "a": ["Alexander Graham Bell", "Thomas Edison", "Nikola Tesla", "Benjamin Franklin"], "c": 0},
        {"q": "What is the currency of Japan?", "a": ["Yen", "Won", "Yuan", "Rupee"], "c": 0},
        {"q": "How many sides does a hexagon have?", "a": ["6", "5", "7", "8"], "c": 0},
        {"q": "What is the tallest building in the world?", "a": ["Burj Khalifa", "Empire State Building", "Shanghai Tower", "One World Trade Center"], "c": 0},
        {"q": "What is the largest desert?", "a": ["Sahara", "Gobi", "Arabian", "Kalahari"], "c": 0},
        {"q": "Who wrote '1984'?", "a": ["George Orwell", "Aldous Huxley", "Ray Bradbury", "Kurt Vonnegut"], "c": 0},
        {"q": "What is the chemical formula for water?", "a": ["H2O", "CO2", "O2", "H2SO4"], "c": 0},
        {"q": "How many planets are in our solar system?", "a": ["8", "9", "7", "10"], "c": 0},
        {"q": "What is the largest land animal?", "a": ["African Elephant", "Giraffe", "Rhinoceros", "Hippopotamus"], "c": 0},
        {"q": "What year did the Titanic sink?", "a": ["1912", "1905", "1920", "1898"], "c": 0},
        {"q": "What is the capital of Australia?", "a": ["Canberra", "Sydney", "Melbourne", "Brisbane"], "c": 0},
        {"q": "Who invented the light bulb?", "a": ["Thomas Edison", "Nikola Tesla", "Benjamin Franklin", "Alexander Graham Bell"], "c": 0},
        {"q": "What is the longest river in the world?", "a": ["Nile", "Amazon", "Mississippi", "Yangtze"], "c": 0},
        {"q": "How many days are in a leap year?", "a": ["366", "365", "364", "367"], "c": 0},
        {"q": "What is the capital of Canada?", "a": ["Ottawa", "Toronto", "Vancouver", "Montreal"], "c": 0},
        {"q": "Who discovered America?", "a": ["Christopher Columbus", "Amerigo Vespucci", "Leif Erikson", "Ferdinand Magellan"], "c": 0},
        {"q": "What is the smallest unit of life?", "a": ["Cell", "Atom", "Molecule", "Organ"], "c": 0},
        {"q": "How many strings does a guitar have?", "a": ["6", "5", "7", "8"], "c": 0},
        {"q": "What is the capital of Italy?", "a": ["Rome", "Milan", "Venice", "Florence"], "c": 0},
        {"q": "Who painted 'The Starry Night'?", "a": ["Vincent van Gogh", "Claude Monet", "Pablo Picasso", "Salvador Dali"], "c": 0},
        {"q": "What is the chemical symbol for iron?", "a": ["Fe", "Ir", "In", "I"], "c": 0},
        {"q": "How many teeth do adults have?", "a": ["32", "28", "30", "34"], "c": 0},
        {"q": "What is the capital of Spain?", "a": ["Madrid", "Barcelona", "Seville", "Valencia"], "c": 0},
        {"q": "Who was the first person on the moon?", "a": ["Neil Armstrong", "Buzz Aldrin", "Yuri Gagarin", "John Glenn"], "c": 0},
        {"q": "What is the largest bird?", "a": ["Ostrich", "Emu", "Condor", "Albatross"], "c": 0},
        {"q": "How many colors are in a rainbow?", "a": ["7", "6", "8", "5"], "c": 0},
      # Multiplied to reach 50+
    ],

     "Biology Honors": [
        {"q": "What is the powerhouse of the cell?", "a": ["Mitochondria", "Nucleus", "Ribosome", "Chloroplast"], "c": 0},
        {"q": "What is the process by which plants make food?", "a": ["Photosynthesis", "Respiration", "Digestion", "Fermentation"], "c": 0},
        {"q": "What is DNA an abbreviation for?", "a": ["Deoxyribonucleic Acid", "Dynamic Nuclear Acid", "Dual Nitrogen Acid", "Direct Nucleotide Acid"], "c": 0},
        {"q": "How many chromosomes do humans have?", "a": ["46", "23", "48", "44"], "c": 0},
        {"q": "What is the basic unit of heredity?", "a": ["Gene", "Chromosome", "Cell", "Protein"], "c": 0},
        {"q": "What type of blood cells fight infection?", "a": ["White blood cells", "Red blood cells", "Platelets", "Plasma cells"], "c": 0},
        {"q": "What is the largest organ in the human body?", "a": ["Skin", "Liver", "Brain", "Heart"], "c": 0},
        {"q": "What is the study of fungi called?", "a": ["Mycology", "Botany", "Zoology", "Microbiology"], "c": 0},
        {"q": "What is osmosis?", "a": ["Movement of water across a membrane", "Movement of glucose", "Cell division", "Protein synthesis"], "c": 0},
        {"q": "What are the building blocks of proteins?", "a": ["Amino acids", "Nucleotides", "Lipids", "Carbohydrates"], "c": 0},
        {"q": "What is the pH of pure water?", "a": ["7", "6", "8", "5"], "c": 0},
        {"q": "What process divides body cells?", "a": ["Mitosis", "Meiosis", "Binary fission", "Budding"], "c": 0},
        {"q": "What is the function of ribosomes?", "a": ["Protein synthesis", "Energy production", "DNA replication", "Lipid storage"], "c": 0},
        {"q": "What is the scientific name for humans?", "a": ["Homo sapiens", "Homo erectus", "Pan troglodytes", "Australopithecus"], "c": 0},
        {"q": "What gas do humans exhale?", "a": ["Carbon dioxide", "Oxygen", "Nitrogen", "Hydrogen"], "c": 0},
        {"q": "What is the main component of cell membranes?", "a": ["Phospholipids", "Proteins", "Carbohydrates", "Nucleic acids"], "c": 0},
        {"q": "What is homeostasis?", "a": ["Maintaining internal balance", "Cell reproduction", "Energy transfer", "Genetic mutation"], "c": 0},
        {"q": "What organelle contains genetic material?", "a": ["Nucleus", "Mitochondria", "Golgi apparatus", "Endoplasmic reticulum"], "c": 0},
        {"q": "What is an enzyme?", "a": ["Biological catalyst", "Type of cell", "Genetic material", "Energy molecule"], "c": 0},
        {"q": "What is cellular respiration?", "a": ["Converting glucose to ATP", "Making proteins", "Dividing cells", "Creating DNA"], "c": 0},
        {"q": "What kingdom do mushrooms belong to?", "a": ["Fungi", "Plantae", "Animalia", "Protista"], "c": 0},
        {"q": "What is the function of chloroplasts?", "a": ["Photosynthesis", "Respiration", "Digestion", "Reproduction"], "c": 0},
        {"q": "What are the four bases in DNA?", "a": ["A, T, G, C", "A, U, G, C", "A, T, C, U", "G, C, T, U"], "c": 0},
        {"q": "What is natural selection?", "a": ["Survival of the fittest", "Random mutation", "Genetic drift", "Artificial breeding"], "c": 0},
        {"q": "What is a heterotroph?", "a": ["Organism that consumes others", "Organism that makes food", "Single-celled organism", "Parasitic organism"], "c": 0},
        {"q": "What is the function of the Golgi apparatus?", "a": ["Package and transport proteins", "Produce energy", "Store DNA", "Break down waste"], "c": 0},
        {"q": "What is a dominant allele?", "a": ["Expressed when present", "Only expressed in pairs", "Recessive trait", "Mutated gene"], "c": 0},
        {"q": "What is the fluid inside cells called?", "a": ["Cytoplasm", "Plasma", "Serum", "Lymph"], "c": 0},
        {"q": "What is the process of cell eating called?", "a": ["Phagocytosis", "Pinocytosis", "Exocytosis", "Diffusion"], "c": 0},
        {"q": "What is the function of the cell wall?", "a": ["Provide structure and support", "Store energy", "Produce proteins", "Regulate temperature"], "c": 0},
        {"q": "What is a mutation?", "a": ["Change in DNA sequence", "Cell death", "Virus infection", "Protein synthesis"], "c": 0},
        {"q": "What is an ecosystem?", "a": ["Community and environment", "Single species", "Type of biome", "Food chain"], "c": 0},
        {"q": "What is ATP?", "a": ["Energy currency of cells", "Type of protein", "Genetic material", "Cell membrane component"], "c": 0},
        {"q": "What is meiosis?", "a": ["Cell division for sex cells", "Cell division for body cells", "Cell growth", "Cell death"], "c": 0},
        {"q": "What is a phenotype?", "a": ["Observable traits", "Genetic makeup", "DNA sequence", "Chromosome number"], "c": 0},
        {"q": "What is symbiosis?", "a": ["Close relationship between species", "Competition", "Predation", "Parasitism only"], "c": 0},
        {"q": "What is transpiration?", "a": ["Water loss from plants", "Plant growth", "Photosynthesis", "Root absorption"], "c": 0},
        {"q": "What are antibodies?", "a": ["Immune system proteins", "Blood cells", "Enzymes", "Hormones"], "c": 0},
        {"q": "What is a food web?", "a": ["Interconnected food chains", "Single food chain", "Producer only", "Consumer only"], "c": 0},
        {"q": "What is biodiversity?", "a": ["Variety of life", "Number of species", "Population size", "Genetic similarity"], "c": 0},
        {"q": "What is the function of lysosomes?", "a": ["Break down waste", "Produce energy", "Store water", "Make proteins"], "c": 0},
        {"q": "What is selective breeding?", "a": ["Choosing traits artificially", "Natural selection", "Random mutation", "Genetic engineering"], "c": 0},
        {"q": "What is a biome?", "a": ["Large ecosystem type", "Small habitat", "Single species area", "Urban environment"], "c": 0},
        {"q": "What is the function of vacuoles?", "a": ["Storage", "Protein synthesis", "Energy production", "DNA replication"], "c": 0},
        {"q": "What is a genotype?", "a": ["Genetic makeup", "Physical appearance", "Behavior pattern", "Cell type"], "c": 0},
        {"q": "What is adaptation?", "a": ["Traits that help survival", "Learned behavior", "Random change", "Environmental damage"], "c": 0},
        {"q": "What is the carbon cycle?", "a": ["Movement of carbon through Earth", "Plant growth only", "Respiration only", "Fossil fuel formation"], "c": 0},
        {"q": "What is a producer in an ecosystem?", "a": ["Organism that makes food", "Organism that eats others", "Decomposer", "Parasite"], "c": 0},
        {"q": "What is the function of the endoplasmic reticulum?", "a": ["Protein and lipid synthesis", "Energy storage", "Waste removal", "Cell division"], "c": 0},
        {"q": "What is a recessive allele?", "a": ["Only expressed in pairs", "Always expressed", "Dominant trait", "Mutated gene"], "c": 0},
    ],
    "AP Human Geography": [
        {"q": "What is the most populous country?", "a": ["India", "China", "USA", "Indonesia"], "c": 0},
        {"q": "What is urbanization?", "a": ["Movement to cities", "Rural development", "Suburban growth", "Population decline"], "c": 0},
        {"q": "What is the Green Revolution?", "a": ["Agricultural productivity increase", "Environmental movement", "Industrial revolution", "Political reform"], "c": 0},
        {"q": "What is cultural diffusion?", "a": ["Spread of cultural traits", "Cultural isolation", "Cultural preservation", "Cultural conflict"], "c": 0},
        {"q": "What is a megacity?", "a": ["City over 10 million", "City over 5 million", "City over 1 million", "Capital city"], "c": 0},
        {"q": "What is gentrification?", "a": ["Renovation of urban areas", "Urban decay", "Suburban sprawl", "Rural migration"], "c": 0},
        {"q": "What is the demographic transition model?", "a": ["Population change stages", "Migration pattern", "Economic development", "Cultural evolution"], "c": 0},
        {"q": "What is subsistence agriculture?", "a": ["Farming for personal use", "Commercial farming", "Industrial farming", "Organic farming"], "c": 0},
        {"q": "What is a lingua franca?", "a": ["Common language for communication", "Native language", "Dead language", "Programming language"], "c": 0},
        {"q": "What is the dependency ratio?", "a": ["Non-workers to workers", "Birth to death rate", "Urban to rural ratio", "Import to export ratio"], "c": 0},
        {"q": "What is a perceptual region?", "a": ["Mental image of a place", "Political boundary", "Climate zone", "Economic zone"], "c": 0},
        {"q": "What is the multiplier effect?", "a": ["Economic growth stimulating more growth", "Population increase", "Cultural spread", "Urban expansion"], "c": 0},
        {"q": "What is a primate city?", "a": ["City much larger than others", "Capital city", "Oldest city", "Coastal city"], "c": 0},
        {"q": "What is carrying capacity?", "a": ["Maximum sustainable population", "Birth rate", "Migration rate", "Death rate"], "c": 0},
        {"q": "What is sovereignty?", "a": ["Independent authority", "Democracy", "Monarchy", "Republic"], "c": 0},
        {"q": "What is globalization?", "a": ["Worldwide integration", "Isolation", "Nationalism", "Localization"], "c": 0},
        {"q": "What is a centrifugal force in geography?", "a": ["Force dividing a state", "Force uniting a state", "Economic force", "Gravitational force"], "c": 0},
        {"q": "What is the gravity model?", "a": ["Interaction based on size/distance", "Population growth", "Economic development", "Cultural exchange"], "c": 0},
        {"q": "What is a functional region?", "a": ["Area organized around a focal point", "Cultural area", "Political boundary", "Physical region"], "c": 0},
        {"q": "What is sustainable development?", "a": ["Meeting needs without depleting resources", "Economic growth", "Population control", "Urban planning"], "c": 0},
        {"q": "What is a supranational organization?", "a": ["Alliance of multiple countries", "Single nation", "City-state", "Colony"], "c": 0},
        {"q": "What is the rank-size rule?", "a": ["City population pattern", "Economic ranking", "Geographic distribution", "Political hierarchy"], "c": 0},
        {"q": "What is a peripheral region?", "a": ["Underdeveloped area", "Urban center", "Wealthy suburb", "Industrial zone"], "c": 0},
        {"q": "What is an ethnic enclave?", "a": ["Cultural neighborhood", "Gated community", "Industrial district", "Shopping area"], "c": 0},
        {"q": "What is the crude birth rate?", "a": ["Births per 1000 people", "Total births", "Birth percentage", "Fertility rate"], "c": 0},
        {"q": "What is the core-periphery model?", "a": ["Developed vs underdeveloped regions", "Urban vs rural", "North vs south", "East vs west"], "c": 0},
        {"q": "What is a buffer state?", "a": ["Country between rivals", "Coastal nation", "Island nation", "Landlocked nation"], "c": 0},
        {"q": "What is agglomeration?", "a": ["Clustering of businesses", "Rural settlement", "Political division", "Cultural segregation"], "c": 0},
        {"q": "What is a formal region?", "a": ["Area with uniformity", "Political boundary", "Urban area", "Natural boundary"], "c": 0},
        {"q": "What is the sector model?", "a": ["Urban land use pattern", "Agricultural pattern", "Migration pattern", "Trade pattern"], "c": 0},
        {"q": "What is a landlocked state?", "a": ["No ocean access", "Island nation", "Coastal state", "Peninsula"], "c": 0},
        {"q": "What is chain migration?", "a": ["Following family to new location", "Seasonal movement", "Forced relocation", "Return migration"], "c": 0},
        {"q": "What is the human development index?", "a": ["Measure of wellbeing", "Population size", "GDP only", "Birth rate"], "c": 0},
        {"q": "What is a shatterbelt?", "a": ["Politically fragile region", "Earthquake zone", "Trade route", "Cultural center"], "c": 0},
        {"q": "What is time-space compression?", "a": ["Technology reducing distance", "Jet lag", "Time zones", "Daylight saving"], "c": 0},
        {"q": "What is the Rostow model?", "a": ["Economic development stages", "Population model", "Urban model", "Migration model"], "c": 0},
        {"q": "What is a vernacular region?", "a": ["Perceived informal area", "Official region", "Climate zone", "Time zone"], "c": 0},
        {"q": "What is deindustrialization?", "a": ["Decline of manufacturing", "Industrial growth", "Automation", "Outsourcing only"], "c": 0},
        {"q": "What is a nation-state?", "a": ["State matching nation", "Empire", "Colony", "Territory"], "c": 0},
        {"q": "What is the von Thünen model?", "a": ["Agricultural land use", "Urban land use", "Industrial location", "Population distribution"], "c": 0},
        {"q": "What is brain drain?", "a": ["Skilled workers leaving", "Education decline", "Memory loss", "Technology transfer"], "c": 0},
        {"q": "What is a conurbation?", "a": ["Merged urban areas", "Single city", "Rural area", "Suburb"], "c": 0},
        {"q": "What is the crude death rate?", "a": ["Deaths per 1000 people", "Total deaths", "Death percentage", "Mortality rate"], "c": 0},
        {"q": "What is a unitary state?", "a": ["Centralized government", "Federal system", "Confederation", "Anarchy"], "c": 0},
        {"q": "What is redlining?", "a": ["Discriminatory lending", "Urban planning", "Zoning", "Infrastructure"], "c": 0},
        {"q": "What is spatial interaction?", "a": ["Movement between places", "Distance measurement", "Map projection", "Border control"], "c": 0},
        {"q": "What is the concentric zone model?", "a": ["Urban rings pattern", "Agricultural zones", "Time zones", "Climate zones"], "c": 0},
        {"q": "What is a stateless nation?", "a": ["Nation without territory", "Failed state", "City-state", "Colony"], "c": 0},
        {"q": "What is pastoral nomadism?", "a": ["Moving with herds", "Settled farming", "Urban living", "Hunting-gathering"], "c": 0},
        {"q": "What is the gravity model used for?", "a": ["Predicting interaction", "Measuring gravity", "Calculating distance", "Mapping terrain"], "c": 0},
    ],
    "Pre-AP English 9": [
        {"q": "What is a metaphor?", "a": ["Comparison without like/as", "Comparison with like/as", "Exaggeration", "Sound repetition"], "c": 0},
        {"q": "What is a simile?", "a": ["Comparison with like/as", "Comparison without like/as", "Human traits to objects", "Extreme exaggeration"], "c": 0},
        {"q": "What is alliteration?", "a": ["Repetition of initial sounds", "Rhyming words", "Similar endings", "Repeated structure"], "c": 0},
        {"q": "What is personification?", "a": ["Human traits to non-human", "Animal characteristics", "Exaggeration", "Sound imitation"], "c": 0},
        {"q": "What is foreshadowing?", "a": ["Hints about future events", "Flashback", "Present action", "Character development"], "c": 0},
        {"q": "What is irony?", "a": ["Opposite of expectation", "Literal meaning", "Exaggeration", "Understatement"], "c": 0},
        {"q": "What is a protagonist?", "a": ["Main character", "Villain", "Supporting character", "Narrator"], "c": 0},
        {"q": "What is an antagonist?", "a": ["Opposing force", "Hero", "Sidekick", "Narrator"], "c": 0},
        {"q": "What is theme?", "a": ["Central message", "Plot summary", "Setting", "Character"], "c": 0},
        {"q": "What is tone?", "a": ["Author's attitude", "Reader's feeling", "Character's emotion", "Plot development"], "c": 0},
        {"q": "What is mood?", "a": ["Reader's feeling", "Author's attitude", "Character's thought", "Plot twist"], "c": 0},
        {"q": "What is imagery?", "a": ["Descriptive language", "Dialogue", "Action", "Narration"], "c": 0},
        {"q": "What is symbolism?", "a": ["Object representing idea", "Literal meaning", "Character name", "Plot device"], "c": 0},
        {"q": "What is a hyperbole?", "a": ["Extreme exaggeration", "Understatement", "Comparison", "Repetition"], "c": 0},
        {"q": "What is onomatopoeia?", "a": ["Words imitating sounds", "Rhyming", "Repetition", "Exaggeration"], "c": 0},
        {"q": "What is conflict?", "a": ["Struggle between forces", "Resolution", "Exposition", "Character development"], "c": 0},
        {"q": "What is exposition?", "a": ["Background information", "Climax", "Resolution", "Rising action"], "c": 0},
        {"q": "What is climax?", "a": ["Turning point", "Beginning", "End", "Background"], "c": 0},
        {"q": "What is resolution?", "a": ["Conflict conclusion", "Beginning", "Middle", "Rising action"], "c": 0},
        {"q": "What is point of view?", "a": ["Narrative perspective", "Theme", "Setting", "Character"], "c": 0},
        {"q": "What is first person POV?", "a": ["Narrator is character (I)", "All-knowing narrator", "Narrator as observer", "No narrator"], "c": 0},
        {"q": "What is third person omniscient?", "a": ["All-knowing narrator", "Single character view", "No narrator", "Character narrating"], "c": 0},
        {"q": "What is characterization?", "a": ["How character is developed", "Plot structure", "Setting description", "Theme statement"], "c": 0},
        {"q": "What is direct characterization?", "a": ["Author tells about character", "Character shows traits", "Dialogue reveals traits", "Action reveals traits"], "c": 0},
        {"q": "What is indirect characterization?", "a": ["Character shows traits", "Author tells traits", "Narrator describes", "Theme reveals"], "c": 0},
        {"q": "What is a stanza?", "a": ["Group of lines in poem", "Single line", "Rhyme scheme", "Poetic device"], "c": 0},
        {"q": "What is rhyme scheme?", "a": ["Pattern of end rhymes", "Internal rhymes", "No rhymes", "Alliteration pattern"], "c": 0},
        {"q": "What is meter?", "a": ["Rhythmic pattern", "Rhyme pattern", "Line length", "Stanza structure"], "c": 0},
        {"q": "What is an allusion?", "a": ["Reference to another work", "Direct quote", "Original idea", "Theme statement"], "c": 0},
        {"q": "What is a motif?", "a": ["Recurring element", "Single occurrence", "Theme", "Symbol"], "c": 0},
        {"q": "What is dialogue?", "a": ["Conversation between characters", "Narration", "Description", "Internal thought"], "c": 0},
        {"q": "What is a flashback?", "a": ["Scene from the past", "Future prediction", "Present action", "Dream sequence"], "c": 0},
        {"q": "What is juxtaposition?", "a": ["Placing opposites together", "Separation", "Similarity", "Repetition"], "c": 0},
        {"q": "What is dramatic irony?", "a": ["Audience knows more than character", "Character knows all", "No one knows", "Author's surprise"], "c": 0},
        {"q": "What is verbal irony?", "a": ["Saying opposite of meaning", "Literal statement", "Exaggeration", "Understatement"], "c": 0},
        {"q": "What is situational irony?", "a": ["Opposite of expected happens", "Expected outcome", "Predictable event", "Character's plan"], "c": 0},
        {"q": "What is a foil?", "a": ["Character contrasting another", "Identical character", "Main character", "Narrator"], "c": 0},
        {"q": "What is a soliloquy?", "a": ["Character speaking alone", "Dialogue", "Narration", "Description"], "c": 0},
        {"q": "What is an aside?", "a": ["Character speaks to audience", "Private dialogue", "Narration", "Stage direction"], "c": 0},
        {"q": "What is syntax?", "a": ["Sentence structure", "Word choice", "Grammar rules", "Punctuation"], "c": 0},
        {"q": "What is diction?", "a": ["Word choice", "Sentence structure", "Theme", "Tone"], "c": 0},
        {"q": "What is connotation?", "a": ["Implied meaning", "Dictionary definition", "Literal meaning", "Author's name"], "c": 0},
        {"q": "What is denotation?", "a": ["Dictionary definition", "Implied meaning", "Emotional association", "Context clue"], "c": 0},
        {"q": "What is an oxymoron?", "a": ["Contradictory terms together", "Similar terms", "Rhyming words", "Repeated phrases"], "c": 0},
        {"q": "What is an epic?", "a": ["Long narrative poem", "Short story", "Play", "Essay"], "c": 0},
        {"q": "What is a sonnet?", "a": ["14-line poem", "8-line poem", "Unlimited lines", "Haiku"], "c": 0},
        {"q": "What is blank verse?", "a": ["Unrhymed iambic pentameter", "Free verse", "Rhymed poetry", "Prose"], "c": 0},
        {"q": "What is free verse?", "a": ["No rhyme or meter", "Strict rhyme scheme", "Iambic pentameter", "Haiku structure"], "c": 0},
        {"q": "Who wrote 'To Kill a Mockingbird'?", "a": ["Harper Lee", "Mark Twain", "F. Scott Fitzgerald", "Ernest Hemingway"], "c": 0},
    ],
    "Computer Programming": [
        {"q": "What does HTML stand for?", "a": ["HyperText Markup Language", "High Tech Modern Language", "Home Tool Markup Language", "Hyperlinks and Text Markup Language"], "c": 0},
        {"q": "What is a variable?", "a": ["Storage location for data", "Type of loop", "Function", "Class"], "c": 0},
        {"q": "What is a loop?", "a": ["Repeated code execution", "Single execution", "Function", "Variable"], "c": 0},
        {"q": "What is a function?", "a": ["Reusable code block", "Variable type", "Loop", "Data structure"], "c": 0},
        {"q": "What is an array?", "a": ["Collection of elements", "Single value", "Function", "Loop"], "c": 0},
        {"q": "What is debugging?", "a": ["Finding and fixing errors", "Writing code", "Running code", "Deleting code"], "c": 0},
        {"q": "What is an algorithm?", "a": ["Step-by-step instructions", "Random process", "Data type", "Variable"], "c": 0},
        {"q": "What does CSS stand for?", "a": ["Cascading Style Sheets", "Computer Style Sheets", "Creative Style System", "Colorful Style Sheets"], "c": 0},
        {"q": "What is a compiler?", "a": ["Translates code to machine language", "Runs code", "Debugs code", "Writes code"], "c": 0},
        {"q": "What is an interpreter?", "a": ["Executes code line by line", "Compiles all code", "Debugs code", "Writes code"], "c": 0},
        {"q": "What is an integer?", "a": ["Whole number", "Decimal number", "Text", "Boolean"], "c": 0},
        {"q": "What is a string?", "a": ["Text data", "Number", "Boolean", "Array"], "c": 0},
        {"q": "What is a boolean?", "a": ["True or false value", "Number", "Text", "Array"], "c": 0},
        {"q": "What is an if statement?", "a": ["Conditional execution", "Loop", "Function", "Variable"], "c": 0},
        {"q": "What is a for loop?", "a": ["Loop with counter", "Infinite loop", "Conditional loop", "No loop"], "c": 0},
        {"q": "What is a while loop?", "a": ["Loop while condition true", "Loop set times", "No loop", "Switch statement"], "c": 0},
        {"q": "What is recursion?", "a": ["Function calling itself", "Loop", "Variable", "Array"], "c": 0},
        {"q": "What is object-oriented programming?", "a": ["Programming with objects", "Functional programming", "Procedural programming", "Assembly programming"], "c": 0},
        {"q": "What is a class?", "a": ["Blueprint for objects", "Function", "Variable", "Loop"], "c": 0},
        {"q": "What is an object?", "a": ["Instance of a class", "Function", "Variable", "Loop"], "c": 0},
        {"q": "What is inheritance?", "a": ["Class inheriting from another", "Creating objects", "Deleting classes", "Function calling"], "c": 0},
        {"q": "What is encapsulation?", "a": ["Hiding data details", "Exposing all data", "Deleting data", "Copying data"], "c": 0},
        {"q": "What is polymorphism?", "a": ["One interface, many forms", "One form only", "No interfaces", "Multiple classes"], "c": 0},
        {"q": "What is a parameter?", "a": ["Function input", "Function output", "Variable", "Loop"], "c": 0},
        {"q": "What is a return value?", "a": ["Function output", "Function input", "Variable", "Loop"], "c": 0},
        {"q": "What is syntax?", "a": ["Code structure rules", "Code meaning", "Code execution", "Code storage"], "c": 0},
        {"q": "What is an IDE?", "a": ["Integrated Development Environment", "Internet Data Exchange", "Internal Debug Engine", "Instant Development Editor"], "c": 0},
        {"q": "What is version control?", "a": ["Tracking code changes", "Running code", "Debugging code", "Writing code"], "c": 0},
        {"q": "What is Git?", "a": ["Version control system", "Programming language", "Database", "Operating system"], "c": 0},
        {"q": "What is a database?", "a": ["Organized data collection", "Programming language", "Function", "Variable"], "c": 0},
        {"q": "What is SQL?", "a": ["Database query language", "Programming language", "Markup language", "Style language"], "c": 0},
        {"q": "What is an API?", "a": ["Application Programming Interface", "Advanced Programming Interface", "Automated Program Interaction", "Applied Programming Integration"], "c": 0},
        {"q": "What is a bug?", "a": ["Error in code", "Feature", "Comment", "Variable"], "c": 0},
        {"q": "What is null?", "a": ["No value", "Zero", "Empty string", "False"], "c": 0},
        {"q": "What is a comment?", "a": ["Non-executed code note", "Executable code", "Variable", "Function"], "c": 0},
        {"q": "What is binary?", "a": ["Base-2 number system", "Base-10 number system", "Base-16 number system", "Text format"], "c": 0},
        {"q": "What is ASCII?", "a": ["Character encoding standard", "Programming language", "Data structure", "Algorithm"], "c": 0},
        {"q": "What is a constant?", "a": ["Unchangeable value", "Variable value", "Function", "Loop"], "c": 0},
        {"q": "What is concatenation?", "a": ["Joining strings", "Splitting strings", "Deleting strings", "Comparing strings"], "c": 0},
        {"q": "What is abstraction?", "a": ["Hiding complexity", "Showing all details", "Deleting code", "Copying code"], "c": 0},
        {"q": "What is a method?", "a": ["Function in a class", "Variable in a class", "Class itself", "Object"], "c": 0},
        {"q": "What is a library?", "a": ["Collection of code", "Single function", "Variable", "Loop"], "c": 0},
        {"q": "What is a framework?", "a": ["Code structure foundation", "Single function", "Variable type", "Data structure"], "c": 0},
        {"q": "What is refactoring?", "a": ["Improving code structure", "Writing new code", "Deleting code", "Running code"], "c": 0},
        {"q": "What is a stack?", "a": ["LIFO data structure", "FIFO data structure", "Random access", "Sorted structure"], "c": 0},
        {"q": "What is a queue?", "a": ["FIFO data structure", "LIFO data structure", "Random access", "Sorted structure"], "c": 0},
        {"q": "What is Big O notation?", "a": ["Algorithm efficiency measure", "Variable type", "Function name", "Class structure"], "c": 0},
        {"q": "What is machine learning?", "a": ["Computers learning from data", "Manual programming", "Database management", "Web development"], "c": 0},
        {"q": "What is Python known for?", "a": ["Readability and simplicity", "Low-level programming", "Game development only", "Hardware programming"], "c": 0},
        {"q": "What is JavaScript used for?", "a": ["Web interactivity", "Database management", "Operating systems", "Hardware control"], "c": 0},
    ],
    "Geometry": [
        {"q": "What is the sum of angles in a triangle?", "a": ["180 degrees", "90 degrees", "360 degrees", "270 degrees"], "c": 0},
        {"q": "What is a right angle?", "a": ["90 degrees", "45 degrees", "180 degrees", "60 degrees"], "c": 0},
        {"q": "What is the formula for area of a circle?", "a": ["πr²", "2πr", "πd", "r²"], "c": 0},
        {"q": "What is the Pythagorean theorem?", "a": ["a² + b² = c²", "a + b = c", "a² = b² + c²", "ab = c"], "c": 0},
        {"q": "How many sides does a hexagon have?", "a": ["6", "5", "7", "8"], "c": 0},
        {"q": "What is the sum of angles in a quadrilateral?", "a": ["360 degrees", "180 degrees", "270 degrees", "450 degrees"], "c": 0},
        {"q": "What is a perpendicular bisector?", "a": ["Line dividing segment at 90°", "Parallel line", "Diagonal line", "Curved line"], "c": 0},
        {"q": "What is the circumference formula?", "a": ["2πr", "πr²", "πd²", "2r"], "c": 0},
        {"q": "What are congruent figures?", "a": ["Same size and shape", "Same shape only", "Same size only", "Different shapes"], "c": 0},
        {"q": "What are similar figures?", "a": ["Same shape, proportional size", "Same size and shape", "Different shapes", "Same size only"], "c": 0},
        {"q": "What is an isosceles triangle?", "a": ["Two equal sides", "Three equal sides", "No equal sides", "Right angle"], "c": 0},
        {"q": "What is an equilateral triangle?", "a": ["Three equal sides", "Two equal sides", "No equal sides", "Right angle"], "c": 0},
        {"q": "What is the area formula for a triangle?", "a": ["½ × base × height", "base × height", "2 × base × height", "base + height"], "c": 0},
        {"q": "What is a polygon?", "a": ["Closed figure with straight sides", "Open figure", "Curved figure", "3D shape"], "c": 0},
        {"q": "What is the area of a rectangle?", "a": ["length × width", "2(length + width)", "length + width", "½ × length × width"], "c": 0},
        {"q": "What is the perimeter of a rectangle?", "a": ["2(length + width)", "length × width", "length + width", "4 × side"], "c": 0},
        {"q": "What is a diameter?", "a": ["Line through circle center", "Half of radius", "Circle edge", "Circle area"], "c": 0},
        {"q": "What is a radius?", "a": ["Center to edge", "Across circle", "Around circle", "Circle area"], "c": 0},
        {"q": "What is a chord?", "a": ["Line segment in circle", "Circle center", "Circle radius", "Outside circle"], "c": 0},
        {"q": "What is a tangent?", "a": ["Line touching circle once", "Line through circle", "Circle radius", "Circle diameter"], "c": 0},
        {"q": "What is complementary angles?", "a": ["Sum to 90 degrees", "Sum to 180 degrees", "Sum to 360 degrees", "Equal angles"], "c": 0},
        {"q": "What is supplementary angles?", "a": ["Sum to 180 degrees", "Sum to 90 degrees", "Sum to 360 degrees", "Equal angles"], "c": 0},
        {"q": "What is a parallelogram?", "a": ["Opposite sides parallel", "All sides equal", "Four right angles", "Three sides"], "c": 0},
        {"q": "What is a rhombus?", "a": ["Four equal sides", "Opposite sides parallel only", "Four right angles", "Three sides"], "c": 0},
        {"q": "What is a trapezoid?", "a": ["One pair parallel sides", "Two pairs parallel sides", "No parallel sides", "All sides equal"], "c": 0},
        {"q": "What is volume of a cube?", "a": ["s³", "6s²", "4s", "s²"], "c": 0},
        {"q": "What is surface area of a cube?", "a": ["6s²", "s³", "4s²", "s²"], "c": 0},
        {"q": "What is a prism?", "a": ["3D shape with parallel bases", "Pyramid", "Sphere", "Cone"], "c": 0},
        {"q": "What is volume of a cylinder?", "a": ["πr²h", "2πrh", "πr²", "⅓πr²h"], "c": 0},
        {"q": "What is volume of a sphere?", "a": ["4/3πr³", "πr³", "4πr²", "2πr³"], "c": 0},
        {"q": "What is surface area of a sphere?", "a": ["4πr²", "4/3πr³", "πr²", "2πr²"], "c": 0},
        {"q": "What is an acute angle?", "a": ["Less than 90 degrees", "90 degrees", "More than 90 degrees", "180 degrees"], "c": 0},
        {"q": "What is an obtuse angle?", "a": ["More than 90, less than 180", "Less than 90", "90 degrees", "180 degrees"], "c": 0},
        {"q": "What is a straight angle?", "a": ["180 degrees", "90 degrees", "360 degrees", "270 degrees"], "c": 0},
        {"q": "What is a reflex angle?", "a": ["More than 180 degrees", "Less than 180 degrees", "90 degrees", "180 degrees"], "c": 0},
        {"q": "What is the distance formula?", "a": ["√[(x₂-x₁)² + (y₂-y₁)²]", "(x₂-x₁) + (y₂-y₁)", "x₂ + y₂", "√(x + y)"], "c": 0},
        {"q": "What is the midpoint formula?", "a": ["((x₁+x₂)/2, (y₁+y₂)/2)", "(x₂-x₁, y₂-y₁)", "(x₁, y₁)", "(x₂, y₂)"], "c": 0},
        {"q": "What is slope formula?", "a": ["(y₂-y₁)/(x₂-x₁)", "y₂ + y₁", "x₂ - x₁", "y₂ × x₂"], "c": 0},
        {"q": "What is a vertical angle?", "a": ["Opposite angles when lines cross", "90 degree angle", "Parallel angles", "Adjacent angles"], "c": 0},
        {"q": "What are alternate interior angles?", "a": ["Inside parallel lines, opposite sides", "Outside parallel lines", "Same side", "No relation"], "c": 0},
        {"q": "What are corresponding angles?", "a": ["Same position on parallel lines", "Opposite positions", "Inside only", "Outside only"], "c": 0},
        {"q": "What is area of a trapezoid?", "a": ["½h(b₁ + b₂)", "h(b₁ + b₂)", "b₁ × b₂", "½b₁ × b₂"], "c": 0},
        {"q": "What is area of a parallelogram?", "a": ["base × height", "½ × base × height", "2 × base × height", "base + height"], "c": 0},
        {"q": "What is a regular polygon?", "a": ["All sides and angles equal", "All sides equal only", "All angles equal only", "No equal parts"], "c": 0},
        {"q": "What is the exterior angle theorem?", "a": ["Exterior = sum of remote interior", "Exterior = one interior", "All exterior equal", "No relation"], "c": 0},
        {"q": "What is scale factor?", "a": ["Ratio of similar figure sides", "Sum of sides", "Difference of sides", "Product of sides"], "c": 0},
        {"q": "What is a transformation?", "a": ["Moving or changing a figure", "Creating a figure", "Deleting a figure", "Measuring a figure"], "c": 0},
        {"q": "What is a reflection?", "a": ["Mirror image flip", "Turning", "Sliding", "Resizing"], "c": 0},
        {"q": "What is a rotation?", "a": ["Turning around a point", "Sliding", "Flipping", "Resizing"], "c": 0},
        {"q": "What is a translation?", "a": ["Sliding without turning", "Turning", "Flipping", "Resizing"], "c": 0},
    ],
    "Algebra 1": [
        {"q": "What is the slope-intercept form?", "a": ["y = mx + b", "ax + by = c", "y = ax²", "x = my + b"], "c": 0},
        {"q": "What does 'm' represent in y=mx+b?", "a": ["Slope", "Y-intercept", "X-intercept", "Constant"], "c": 0},
        {"q": "What is the slope of a horizontal line?", "a": ["0", "1", "Undefined", "-1"], "c": 0},
        {"q": "What is the slope of a vertical line?", "a": ["Undefined", "0", "1", "-1"], "c": 0},
        {"q": "What is a linear equation?", "a": ["Straight line graph", "Curved graph", "Parabola", "Circle"], "c": 0},
        {"q": "What is a coefficient?", "a": ["Number before variable", "Exponent", "Constant", "Variable"], "c": 0},
        {"q": "What is a constant?", "a": ["Number without variable", "Variable", "Exponent", "Coefficient"], "c": 0},
        {"q": "What is an exponent?", "a": ["Power of a number", "Base number", "Coefficient", "Variable"], "c": 0},
        {"q": "What is x² called?", "a": ["X squared", "X doubled", "X times two", "Two x"], "c": 0},
        {"q": "What is the distributive property?", "a": ["a(b + c) = ab + ac", "a + b = b + a", "ab = ba", "(a + b) + c = a + (b + c)"], "c": 0},
        {"q": "What is the commutative property?", "a": ["a + b = b + a", "a(b + c) = ab + ac", "a + 0 = a", "(a + b) + c = a + (b + c)"], "c": 0},
        {"q": "What is the associative property?", "a": ["(a + b) + c = a + (b + c)", "a + b = b + a", "a(b + c) = ab + ac", "a + 0 = a"], "c": 0},
        {"q": "What is an inequality?", "a": ["Statement with <, >, ≤, or ≥", "Equation", "Expression", "Function"], "c": 0},
        {"q": "What is the solution to x + 5 = 10?", "a": ["5", "15", "-5", "10"], "c": 0},
        {"q": "What is the solution to 2x = 10?", "a": ["5", "20", "12", "8"], "c": 0},
        {"q": "What is a monomial?", "a": ["One term", "Two terms", "Three terms", "Many terms"], "c": 0},
        {"q": "What is a binomial?", "a": ["Two terms", "One term", "Three terms", "Many terms"], "c": 0},
        {"q": "What is a trinomial?", "a": ["Three terms", "One term", "Two terms", "Many terms"], "c": 0},
        {"q": "What is a polynomial?", "a": ["Sum of terms with variables", "Single term", "No variables", "Division only"], "c": 0},
        {"q": "What is the zero product property?", "a": ["If ab = 0, then a = 0 or b = 0", "a × 0 = a", "0 + a = 0", "a - 0 = a"], "c": 0},
        {"q": "What is factoring?", "a": ["Breaking into multiplication", "Adding terms", "Subtracting", "Dividing"], "c": 0},
        {"q": "What is the GCF?", "a": ["Greatest Common Factor", "General Common Form", "Greatest Common Formula", "General Coefficient Factor"], "c": 0},
        {"q": "What is FOIL method?", "a": ["First, Outer, Inner, Last", "Factoring Only In Lines", "First Order Integration Law", "Function Of Inner Limits"], "c": 0},
        {"q": "What is a quadratic equation?", "a": ["ax² + bx + c = 0", "ax + b = 0", "ax³ + bx² = 0", "a/x = b"], "c": 0},
        {"q": "What is the quadratic formula?", "a": ["x = (-b ± √(b²-4ac))/(2a)", "x = -b/2a", "x = b²-4ac", "x = 2a/b"], "c": 0},
        {"q": "What is a parabola?", "a": ["U-shaped curve", "Straight line", "Circle", "Hyperbola"], "c": 0},
        {"q": "What is the vertex of a parabola?", "a": ["Highest or lowest point", "Y-intercept", "X-intercept", "Slope"], "c": 0},
        {"q": "What is the axis of symmetry?", "a": ["Vertical line through vertex", "Horizontal line", "Diagonal line", "Curved line"], "c": 0},
        {"q": "What is a system of equations?", "a": ["Multiple equations together", "Single equation", "Inequality", "Expression"], "c": 0},
        {"q": "What is substitution method?", "a": ["Replace variable with expression", "Add equations", "Subtract equations", "Multiply equations"], "c": 0},
        {"q": "What is elimination method?", "a": ["Add/subtract to eliminate variable", "Replace variables", "Factor equations", "Graph equations"], "c": 0},
        {"q": "What is the domain?", "a": ["All possible x values", "All possible y values", "Slope", "Y-intercept"], "c": 0},
        {"q": "What is the range?", "a": ["All possible y values", "All possible x values", "Slope", "X-intercept"], "c": 0},
        {"q": "What is a function?", "a": ["Each x has one y", "Each y has one x", "Multiple y per x", "No relation"], "c": 0},
        {"q": "What is function notation?", "a": ["f(x)", "y", "x", "m"], "c": 0},
        {"q": "What is absolute value?", "a": ["Distance from zero", "Negative value", "Square value", "Half value"], "c": 0},
        {"q": "What is |−5|?", "a": ["5", "-5", "0", "10"], "c": 0},
        {"q": "What is a radical?", "a": ["Root symbol", "Exponent", "Variable", "Coefficient"], "c": 0},
        {"q": "What is √16?", "a": ["4", "8", "2", "16"], "c": 0},
        {"q": "What is an irrational number?", "a": ["Non-repeating decimal", "Integer", "Fraction", "Whole number"], "c": 0},
        {"q": "What is a rational number?", "a": ["Can be written as fraction", "Cannot be fraction", "Only integers", "Only decimals"], "c": 0},
        {"q": "What is the identity property of addition?", "a": ["a + 0 = a", "a + b = b + a", "a × 1 = a", "a + a = 2a"], "c": 0},
        {"q": "What is the identity property of multiplication?", "a": ["a × 1 = a", "a × 0 = 0", "a × b = b × a", "a × a = a²"], "c": 0},
        {"q": "What is the inverse of addition?", "a": ["Subtraction", "Multiplication", "Division", "Exponentiation"], "c": 0},
        {"q": "What is the inverse of multiplication?", "a": ["Division", "Subtraction", "Addition", "Square root"], "c": 0},
        {"q": "What is direct variation?", "a": ["y = kx", "y = k/x", "y = kx²", "y = k + x"], "c": 0},
        {"q": "What is inverse variation?", "a": ["y = k/x", "y = kx", "y = kx²", "y = k + x"], "c": 0},
        {"q": "What is scientific notation?", "a": ["a × 10ⁿ", "10 × aⁿ", "a + 10ⁿ", "a/10ⁿ"], "c": 0},
        {"q": "What is the order of operations?", "a": ["PEMDAS", "PEDMAS", "PAMDSE", "DAPMES"], "c": 0},
        {"q": "What does PEMDAS stand for?", "a": ["Parentheses, Exponents, Multiply/Divide, Add/Subtract", "Please Excuse My Dear Aunt Sally", "Powers, Equations, Multiplication, Division", "Parentheses, Equations, Math, Division"], "c": 0},
    ],
    "TSA Coding": [
    {"q":"Which function outputs text to the screen in Python?","a":["echo()","print()","write()","output()"],"c":1},
    {"q":"What data type is returned by input() by default?","a":["int","float","str","bool"],"c":2},
{"q":"Which symbol starts a comment in Python?","a":["//","#","--","/"],"c":1},
{"q":"Which keyword creates a function?","a":["func","def","function","define"],"c":1},
{"q":"What will type(3.14) return?","a":["int","float","double","decimal"],"c":1},
{"q":"Which operator means exponentiation?","a":["^","","//","%"],"c":1},
{"q":"What does len([1,2,3]) return?","a":["2","3","4","Error"],"c":1},
{"q":"Which value represents False?","a":["1","'False'","False","0.0"],"c":2},
{"q":"Which keyword is used for loops that repeat a fixed number of times?","a":["repeat","while","for","loop"],"c":2},
{"q":"What does // do in Python?","a":["Modulo","Division","Floor division","Exponent"],"c":2},
{"q":"Which of these is mutable?","a":["tuple","string","list","int"],"c":2},
{"q":"Which function converts text to an integer?","a":["str()","int()","float()","bool()"],"c":1},
{"q":"What is the output of bool(0)?","a":["True","False","0","Error"],"c":1},
{"q":"Which keyword exits a loop early?","a":["stop","exit","break","end"],"c":2},
{"q":"Which operator checks inequality?","a":["==","!=","<>","="],"c":1},
{"q":"What does range(5) generate?","a":["0 to 5","1 to 5","0 to 4","1 to 4"],"c":2},
{"q":"Which data type stores key-value pairs?","a":["list","tuple","set","dict"],"c":3},
{"q":"What will '5' + '3' evaluate to?","a":["8","53","Error","15"],"c":1},
{"q":"Which keyword handles exceptions?","a":["catch","try","except","error"],"c":2},
{"q":"What does type(True) return?","a":["int","bool","str","logic"],"c":1},
{"q":"Which function gives the absolute value?","a":["abs()","round()","pow()","sqrt()"],"c":0},
{"q":"Which operator performs modulo?","a":["%","//","","/"],"c":0},
{"q":"What does continue do in a loop?","a":["Stops loop","Skips iteration","Restarts loop","Ends program"],"c":1},
{"q":"Which method adds an item to a list?","a":["add()","append()","insert()","extend()"],"c":1},
{"q":"What will len('Python') return?","a":["5","6","7","Error"],"c":1},
{"q":"Which keyword creates a conditional?","a":["if","when","check","case"],"c":0},
{"q":"Which operator is logical AND?","a":["&&","and","&","AND"],"c":1},
{"q":"What is the output of 2 ** 3?","a":["6","8","9","Error"],"c":1},
{"q":"Which function rounds a number?","a":["round()","floor()","ceil()","approx()"],"c":0},
{"q":"Which structure does not allow duplicates?","a":["list","tuple","set","dict"],"c":2},
{"q":"Which keyword defines a constant in Python?","a":["const","final","static","None"],"c":3},
{"q":"What does isinstance(5,int) return?","a":["True","False","5","Error"],"c":0},
{"q":"Which loop runs while a condition is true?","a":["for","repeat","while","loop"],"c":2},
{"q":"Which method removes an item by value from a list?","a":["pop()","remove()","delete()","clear()"],"c":1},
{"q":"What does input() do?","a":["Prints output","Gets user input","Stops program","Converts types"],"c":1},
{"q":"Which keyword creates an empty function block?","a":["pass","skip","empty","none"],"c":0},
{"q":"What does len({}) return?","a":["0","1","Error","None"],"c":0},
{"q":"Which operator is logical OR?","a":["||","or","|","OR"],"c":1},
{"q":"What is the result of 7 % 3?","a":["1","2","3","4"],"c":1},
{"q":"Which keyword defines a class?","a":["object","define","class","struct"],"c":2},
{"q":"Which data type is immutable?","a":["list","dict","set","tuple"],"c":3},
{"q":"What does .upper() do?","a":["Lowercase text","Uppercase text","Reverse text","Capitalize"],"c":1},
{"q":"Which function returns the largest value?","a":["max()","high()","top()","big()"],"c":0},
{"q":"Which keyword returns a value from a function?","a":["give","return","send","output"],"c":1},
{"q":"What does len(range(3)) return?","a":["2","3","4","Error"],"c":1},
{"q":"Which symbol is used for assignment?","a":["==","=","=>",":"],"c":1},
{"q":"Which method clears a list?","a":["remove()","delete()","clear()","empty()"],"c":2},
{"q":"What is the default file mode for open()?","a":["r","w","a","x"],"c":0},
{"q":"Which keyword checks multiple conditions?","a":["elif","else if","elseif","switch"],"c":0},
{"q":"What does bool('') return?","a":["True","False","None","Error"],"c":1},
{"q":"Which operator has highest precedence?","a":["+","","","-"],"c":2},
{"q":"Which function converts to float?","a":["int()","str()","float()","bool()"],"c":2},
{"q":"What does len((1,)) return?","a":["0","1","Error","None"],"c":1},
{"q":"Which keyword handles cleanup code?","a":["finally","end","close","done"],"c":0},
{"q":"What does list() do?","a":["Creates list","Clears list","Sorts list","Deletes list"],"c":0},
{"q":"Which method sorts a list in place?","a":["sort()","sorted()","order()","arrange()"],"c":0},
{"q":"What does sorted() return?","a":["None","New list","Tuple","Set"],"c":1},
{"q":"Which data type uses curly braces?","a":["list","tuple","set","string"],"c":2},
{"q":"Which function returns the smallest value?","a":["min()","low()","small()","least()"],"c":0},
{"q":"What does break do?","a":["Ends loop","Skips iteration","Restarts loop","Pauses loop"],"c":0},
{"q":"Which operator is membership test?","a":["in","has","contains","exists"],"c":0},
{"q":"What does 'a' in 'apple' return?","a":["True","False","1","Error"],"c":0},
{"q":"Which keyword deletes a variable?","a":["remove","delete","del","clear"],"c":2},
{"q":"Which function gets user input as text?","a":["scan()","input()","read()","get()"],"c":1},
{"q":"Which data type is ordered?","a":["set","dict","list","None"],"c":2},
{"q":"What does .strip() do?","a":["Removes spaces","Adds spaces","Replaces spaces","Counts spaces"],"c":0},
{"q":"Which method removes last item of list?","a":["pop()","remove()","del()","clear()"],"c":0},
{"q":"Which keyword creates an infinite loop?","a":["loop","for","while","repeat"],"c":2},
{"q":"What does None represent?","a":["Zero","False","No value","Empty string"],"c":2},
{"q":"Which function opens a file?","a":["file()","open()","read()","load()"],"c":1},
{"q":"Which operator compares values?","a":["=","==","=>","<=>"],"c":1},
{"q":"Which function counts items?","a":["count()","len()","size()","total()"],"c":1},
{"q":"What does .lower() do?","a":["Uppercase","Lowercase","Capitalize","Reverse"],"c":1},
{"q":"Which keyword imports modules?","a":["load","import","include","use"],"c":1},
{"q":"Which function exits a program?","a":["stop()","exit()","quit()","end()"],"c":2},
{"q":"What does range(1,4) produce?","a":["1,2,3","1,2,3,4","0,1,2,3","Error"],"c":0},
{"q":"Which operator performs logical NOT?","a":["!","not","~","NOT"],"c":1},
{"q":"Which data type stores unique items?","a":["list","tuple","set","dict"],"c":2},
{"q":"What does .isdigit() check?","a":["Letters","Spaces","Digits","Symbols"],"c":2},
{"q":"Which keyword creates inheritance?","a":["inherits","extends","class","None"],"c":3},
{"q":"What does len({'a':1}) return?","a":["0","1","2","Error"],"c":1},
{"q":"Which operator does string repetition?","a":["+","*","","//"],"c":1},
{"q":"What does type([]) return?","a":["list","array","tuple","set"],"c":0},
{"q":"Which function evaluates expressions?","a":["eval()","exec()","run()","calc()"],"c":0},
{"q":"Which method adds multiple items to a list?","a":["add()","extend()","append()","insert()"],"c":1},
{"q":"Which keyword handles errors?","a":["try","catch","except","handle"],"c":2},
{"q":"What does open('file','w') do?","a":["Reads file","Writes file","Appends file","Deletes file"],"c":1},
{"q":"Which operator compares object identity?","a":["==","is","=","equals"],"c":1},
{"q":"What does bool([]) return?","a":["True","False","None","Error"],"c":1},
{"q":"Which function converts to string?","a":["str()","text()","string()","char()"],"c":0},
{"q":"Which loop checks condition first?","a":["for","while","do while","repeat"],"c":1},
{"q":"What does .keys() return?","a":["Values","Items","Keys","Pairs"],"c":2},
{"q":"Which method removes all items from dict?","a":["remove()","delete()","clear()","pop()"],"c":2},
{"q":"Which keyword stops a function?","a":["break","stop","return","exit"],"c":2},
{"q":"What does type(None) return?","a":["None","null","NoneType","void"],"c":2},
{"q":"Which function checks length?","a":["count()","size()","len()","measure()"],"c":2},
{"q":"Which operator joins strings?","a":["+","&","*","|"],"c":0},
{"q":"What does .values() return?","a":["Keys","Values","Items","Pairs"],"c":1},
{"q":"Which keyword creates a loop?","a":["repeat","loop","for","iterate"],"c":2},
{"q":"Which function raises an error?","a":["error()","raise()","throw()","except()"],"c":1},
{"q":"What does 'Python'[0] return?","a":["P","y","Error","None"],"c":0},
{"q":"Which data type is unordered?","a":["list","tuple","set","string"],"c":2},
{"q":"Which method checks string prefix?","a":["startswith()","begins()","prefix()","check()"],"c":0},
{"q":"Which function generates numbers?","a":["range()","nums()","count()","gen()"],"c":0},
{"q":"What does bool('0') return?","a":["True","False","0","Error"],"c":0},
{"q":"Which keyword skips loop iteration?","a":["pass","skip","continue","break"],"c":2},
{"q":"Which operator divides and returns float?","a":["/","//","%",""],"c":0},
{"q":"Which function removes whitespace?","a":["strip()","clean()","trim()","remove()"],"c":0},
{"q":"What does len(set()) return?","a":["0","1","Error","None"],"c":0},
{"q":"Which keyword defines exception handling?","a":["try","except","finally","All"],"c":3},
{"q":"What does .pop() return?","a":["Index","Removed item","None","Boolean"],"c":1},
{"q":"Which function converts to boolean?","a":["bool()","logic()","truth()","tf()"],"c":0},
{"q":"Which keyword creates a module alias?","a":["as","alias","rename","with"],"c":0},
{"q":"What does type({}) return?","a":["set","dict","list","tuple"],"c":1},
{"q":"Which operator checks containment?","a":["in","has","within","contains"],"c":0},
{"q":"Which function pauses execution?","a":["wait()","sleep()","pause()","delay()"],"c":1},
{"q":"What does len('') return?","a":["0","1","Error","None"],"c":0},
{"q":"Which keyword ends a conditional?","a":["end","stop","None","Implicit"],"c":3},
{"q":"Which method reverses a list?","a":["reverse()","flip()","back()","invert()"],"c":0},
{"q":"Which function finds power?","a":["pow()","power()","exp()",""],"c":0},
{"q":"What does bool(None) return?","a":["True","False","None","Error"],"c":1}
]
}

class TriviaView(discord.ui.View):
    """View for trivia question buttons"""
    
    def __init__(self, question_data: dict, players: List[discord.User], scores: Dict[int, int], 
                 questions_left: int, category: str, interaction: discord.Interaction, 
                 time_limit: int = 30, host: discord.User = None):
        super().__init__(timeout=time_limit if time_limit > 0 else None)
        self.question_data = question_data
        self.players = players
        self.scores = scores
        self.questions_left = questions_left
        self.category = category
        self.original_interaction = interaction
        self.time_limit = time_limit
        self.host = host
        self.answered = set()
        self.timer_message = None
        self.timer_task = None
        
        # Create buttons for each answer
        for idx, answer in enumerate(question_data["a"]):
            button = discord.ui.Button(label=answer, style=discord.ButtonStyle.primary, custom_id=str(idx))
            button.callback = self.create_callback(idx)
            self.add_item(button)
        
        # Add end game button for host
        if host:
            end_button = discord.ui.Button(label="🏁 End Game", style=discord.ButtonStyle.danger, custom_id="end_game")
            end_button.callback = self.end_game_callback
            self.add_item(end_button)
        
        # Start countdown timer if time limit is set
        if time_limit > 0:
            self.timer_task = asyncio.create_task(self.start_countdown())
    
    def create_callback(self, idx: int):
        """Create callback for answer button"""
        async def button_callback(interaction: discord.Interaction):
            # Check if player is in game
            if interaction.user.id not in [p.id for p in self.players]:
                await interaction.response.send_message("You're not in this game!", ephemeral=True)
                return
            
            # Check if already answered
            if interaction.user.id in self.answered:
                await interaction.response.send_message("You've already answered!", ephemeral=True)
                return
            
            self.answered.add(interaction.user.id)
            
            # Check if correct
            if idx == self.question_data["c"]:
                self.scores[interaction.user.id] += 1
                await interaction.response.send_message("✅ Correct!", ephemeral=True)
            else:
                correct_answer = self.question_data['a'][self.question_data['c']]
                await interaction.response.send_message(f"❌ Wrong! Correct answer: {correct_answer}", ephemeral=True)
            
            # Check if all players answered
            if len(self.answered) == len(self.players):
                self.stop()
                await self.next_question()
        
        return button_callback
    
    async def end_game_callback(self, interaction: discord.Interaction):
        """Handle end game button"""
        if interaction.user.id != self.host.id:
            await interaction.response.send_message("Only the host can end the game!", ephemeral=True)
            return
        
        # Cancel timer if running
        if self.timer_task and not self.timer_task.done():
            self.timer_task.cancel()
        
        self.stop()
        await end_trivia_game(self.original_interaction, self.players, self.scores)
        await interaction.response.send_message("Game ended by host!", ephemeral=True)
    
    async def start_countdown(self):
        """Start countdown timer"""
        remaining = self.time_limit
        while remaining > 0 and not self.is_finished():
            # Update embed with countdown
            embed = create_game_embed(
                title=f"🎯 {self.category} Trivia",
                description=f"**Question:** {self.question_data['q']}\n\n**Time remaining:** {remaining}s\n**Questions remaining:** {self.questions_left}",
                color=discord.Color.blue()
            )
            
            # Add scores
            score_text = "\n".join([f"{p.mention}: {self.scores.get(p.id, 0)} points" for p in self.players])
            embed.add_field(name="📊 Current Scores", value=score_text, inline=False)
            
            try:
                await self.original_interaction.edit_original_response(embed=embed, view=self)
            except:
                pass  # Message might be deleted
            
            await asyncio.sleep(1)
            remaining -= 1
        
        if not self.is_finished():
            self.stop()
            await self.on_timeout()
    
    async def on_timeout(self):
        """Handle timeout"""
        # Cancel timer task if running
        if self.timer_task and not self.timer_task.done():
            self.timer_task.cancel()
        
        await self.original_interaction.edit_original_response(content="⏱️ Time's up! Moving to next question...", view=None)
        await self.next_question()
    
    async def next_question(self):
        """Move to next question or end game"""
        self.questions_left -= 1
        
        if self.questions_left > 0:
            await asyncio.sleep(2)
            await start_trivia_question(self.original_interaction, self.players, self.category, 
                                       self.questions_left, self.scores, self.time_limit, self.host)
        else:
            await end_trivia_game(self.original_interaction, self.players, self.scores)


async def start_trivia_question(interaction: discord.Interaction, players: List[discord.User], 
                                category: str, questions_left: int, scores: Dict[int, int], 
                                time_limit: int = 30, host: discord.User = None):
    """Start a new trivia question"""
    question = random.choice(TRIVIA_QUESTIONS[category])
    
    embed = create_game_embed(
        title=f"🎯 {category} Trivia",
        description=f"**Question:** {question['q']}\n\n**Questions remaining:** {questions_left}",
        color=discord.Color.blue()
    )
    
    # Add scores
    score_text = "\n".join([f"{p.mention}: {scores.get(p.id, 0)} points" for p in players])
    embed.add_field(name="📊 Current Scores", value=score_text, inline=False)
    
    view = TriviaView(question, players, scores, questions_left, category, interaction, time_limit, host)
    
    # Send each question as a new message
    await interaction.followup.send(embed=embed, view=view)


async def end_trivia_game(interaction: discord.Interaction, players: List[discord.User], scores: Dict[int, int]):
    """End the trivia game and show results"""
    embed = create_game_embed(
        title="🎉 Trivia Game Over!",
        description="Here are the final scores:",
        color=discord.Color.gold()
    )
    
    # Sort players by score
    sorted_players = sorted(players, key=lambda p: scores.get(p.id, 0), reverse=True)
    
    for idx, player in enumerate(sorted_players, 1):
        medal = "🥇" if idx == 1 else "🥈" if idx == 2 else "🥉" if idx == 3 else "🏅"
        embed.add_field(name=f"{medal} {player.name}", value=f"{scores.get(player.id, 0)} points", inline=False)
    
    if len(players) > 1:
        winner = sorted_players[0]
        embed.set_footer(text=f"👑 Winner: {winner.name}!")
    
    await interaction.followup.send(embed=embed)


class Trivia(commands.Cog):
    """Trivia game cog"""
    
    def __init__(self, bot: commands.Bot):
        self.bot = bot
    
    @app_commands.command(name="trivia", description="Start a trivia game")
    @app_commands.describe(
        category="Choose a trivia category",
        questions="Number of questions (1-20)",
        time_limit="Time limit per question in seconds (0 for unlimited)",
        opponent="Optional: Challenge another player"
    )
    @app_commands.choices(category=[
        app_commands.Choice(name="General Knowledge", value="General Knowledge"),
        app_commands.Choice(name="Biology Honors", value="Biology Honors"),
        app_commands.Choice(name="AP Human Geography", value="AP Human Geography"),
        app_commands.Choice(name="Pre-AP English 9", value="Pre-AP English 9"),
        app_commands.Choice(name="Computer Programming", value="Computer Programming"),
        app_commands.Choice(name="Geometry", value="Geometry"),
        app_commands.Choice(name="Algebra 1", value="Algebra 1"),
        app_commands.Choice(name="TSA Coding", value="TSA Coding"),
    ])
    async def trivia(
        self, 
        interaction: discord.Interaction, 
        category: str,
        questions: int = 5,
        time_limit: int = 30,
        opponent: discord.User = None
    ):
        """Start a trivia game"""
        # Validate questions
        if questions < 1 or questions > 20:
            await interaction.response.send_message("Please choose between 1-20 questions!", ephemeral=True)
            return
        
        # Validate time limit
        if time_limit < 0 or time_limit > 300:
            await interaction.response.send_message("Time limit must be between 0-300 seconds!", ephemeral=True)
            return
        
        # Setup players
        players = [interaction.user]
        if opponent:
            if opponent.bot:
                await interaction.response.send_message("You can't play against a bot!", ephemeral=True)
                return
            players.append(opponent)
        
        scores = {p.id: 0 for p in players}
        
        await interaction.response.defer()
        await start_trivia_question(interaction, players, category, questions, scores, time_limit, interaction.user)


async def setup(bot: commands.Bot):
    """Setup function for cog"""
    await bot.add_cog(Trivia(bot))