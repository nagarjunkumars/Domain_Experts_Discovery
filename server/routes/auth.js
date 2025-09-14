const express = require('express');
const router = express.Router();
const bcrypt = require('bcryptjs');
const User = require('../models/User');

// Register endpoint
router.post('/register', async (req, res) => {
  const { name, email, password } = req.body;

  if (!name || !email || !password) {
    return res.status(400).json({ message: 'Please fill all fields.' });
  }

  try {
    const existingUser = await User.findOne({ email });
    if (existingUser) {
      return res.status(409).json({ message: 'Email already registered.' });
    }

    const salt = await bcrypt.genSalt(10);
    const hashedPassword = await bcrypt.hash(password, salt);

    const user = new User({
      name,
      email,
      password: hashedPassword,
      savedExperts: [],
      recentSearches: [], // Initialize recentSearches array on registration
    });

    await user.save();
    res.status(201).json({ message: 'User registered successfully.' });
  } catch (err) {
    console.error(err);
    res.status(500).json({ message: 'Server error during registration.' });
  }
});

// Login endpoint
router.post('/login', async (req, res) => {
  const { email, password } = req.body;

  try {
    const user = await User.findOne({ email });
    if (!user) {
      return res.status(404).json({ message: 'User not found.' });
    }

    const isMatch = await bcrypt.compare(password, user.password);
    if (!isMatch) {
      return res.status(401).json({ message: 'Invalid password.' });
    }

    const token = 'dummy-token-for-demo'; // Replace with real token logic if desired
    res.json({
      token,
      message: 'Login successful.',
      name: user.name,
      email: user.email,
    });
  } catch (err) {
    console.error(err);
    res.status(500).json({ message: 'Server error during login.' });
  }
});

// Get current logged-in user info - endpoint: /api/auth/me
router.get('/me', async (req, res) => {
  const email = req.query.email || req.headers['x-user-email'];
  if (!email) {
    return res.status(400).json({ message: 'No user email provided.' });
  }
  try {
    const user = await User.findOne({ email }).select('-password');
    if (!user) {
      return res.status(404).json({ message: 'User not found.' });
    }
    res.json(user);
  } catch (err) {
    console.error(err);
    res.status(500).json({ message: 'Server error while fetching user info.' });
  }
});

// Save expert for logged-in user
router.post('/save-expert', async (req, res) => {
  const { email, expertId } = req.body;

  try {
    const user = await User.findOne({ email });
    if (!user) {
      return res.status(404).json({ message: 'User not found.' });
    }

    if (user.savedExperts.includes(expertId)) {
      return res.status(400).json({ message: 'Expert already saved.' });
    }

    user.savedExperts.push(expertId);
    await user.save();
    res.json({ message: 'Expert saved successfully.' });
  } catch (err) {
    console.error(err);
    res.status(500).json({ message: 'Server error while saving expert.' });
  }
});

// Get saved experts for logged-in user
router.get('/get-saved-experts', async (req, res) => {
  const { email } = req.query;

  try {
    const user = await User.findOne({ email });
    if (!user) {
      return res.status(404).json({ message: 'User not found.' });
    }

    res.json({ savedExperts: user.savedExperts });
  } catch (err) {
    console.error(err);
    res.status(500).json({ message: 'Server error while fetching saved experts.' });
  }
});

// Remove a saved expert for logged-in user
router.post('/remove-saved-expert', async (req, res) => {
  const { email, expertId } = req.body;

  try {
    const user = await User.findOne({ email });
    if (!user) {
      return res.status(404).json({ message: 'User not found.' });
    }

    // Remove the expertId from savedExperts array (if present)
    user.savedExperts = user.savedExperts.filter(id => id.toString() !== expertId);
    await user.save();

    res.json({ message: 'Expert removed successfully.' });
  } catch (err) {
    console.error(err);
    res.status(500).json({ message: 'Server error while removing expert.' });
  }
});


// *** New recent searches routes ***

// Save a recent search for user (max 10 unique recent searches)
router.post('/save-recent-search', async (req, res) => {
  const { email, searchQuery } = req.body;

  if (!email || !searchQuery) {
    return res.status(400).json({ message: 'Email and searchQuery are required.' });
  }

  try {
    const user = await User.findOne({ email });
    if (!user) return res.status(404).json({ message: 'User not found.' });

    // Add new search, remove duplicates, keep max 10
    user.recentSearches = [searchQuery, ...user.recentSearches.filter(q => q !== searchQuery)].slice(0, 10);

    await user.save();
    res.json({ message: 'Recent search saved successfully.', recentSearches: user.recentSearches });
  } catch (error) {
    console.error(error);
    res.status(500).json({ message: 'Server error while saving recent search.' });
  }
});

// Get recent searches for user
router.get('/recent-searches', async (req, res) => {
  const { email } = req.query;
  if (!email) {
    return res.status(400).json({ message: 'Email is required.' });
  }

  try {
    const user = await User.findOne({ email }).select('recentSearches');
    if (!user) return res.status(404).json({ message: 'User not found.' });
    res.json({ recentSearches: user.recentSearches || [] });
  } catch (error) {
    console.error(error);
    res.status(500).json({ message: 'Server error while fetching recent searches.' });
  }
});


module.exports = router;
