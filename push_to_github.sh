#!/bin/bash
# GitHub Push Script - Digital Platform Restore Point
# Run this script after creating your GitHub repository

# INSTRUCTIONS:
# 1. Create a GitHub repository at https://github.com (private recommended)
# 2. Copy the repository URL from GitHub
# 3. Replace YOUR_GITHUB_REPO_URL below with your actual URL
# 4. Run: bash push_to_github.sh

# ====================================
# CONFIGURATION
# ====================================

GITHUB_REPO_URL="YOUR_GITHUB_REPO_URL"  # Replace this!
# Example: https://github.com/username/digital-platform.git
# Or SSH: git@github.com:username/digital-platform.git

# ====================================
# VALIDATION
# ====================================

if [ "$GITHUB_REPO_URL" = "YOUR_GITHUB_REPO_URL" ]; then
    echo "❌ ERROR: Please edit this script and set GITHUB_REPO_URL"
    echo ""
    echo "Steps:"
    echo "1. Create GitHub repository at https://github.com"
    echo "2. Copy the repository URL"
    echo "3. Edit push_to_github.sh and replace YOUR_GITHUB_REPO_URL"
    echo "4. Run: bash push_to_github.sh"
    exit 1
fi

# ====================================
# SETUP
# ====================================

echo "🚀 Digital Platform - GitHub Push Script"
echo "========================================"
echo ""
echo "Repository: $GITHUB_REPO_URL"
echo ""

# Navigate to repository
cd /home/alhadi/digital_employees

# Check if remote already exists
if git remote | grep -q "^origin$"; then
    echo "⚠️  Remote 'origin' already exists. Updating URL..."
    git remote set-url origin "$GITHUB_REPO_URL"
else
    echo "✓ Adding remote 'origin'..."
    git remote add origin "$GITHUB_REPO_URL"
fi

# Verify remote
echo ""
echo "Remote configuration:"
git remote -v

# ====================================
# PUSH
# ====================================

echo ""
echo "📤 Pushing to GitHub..."
echo ""

# Push main branch
echo "→ Pushing main branch..."
if git push -u origin main; then
    echo "✅ Main branch pushed successfully"
else
    echo "❌ Failed to push main branch"
    echo ""
    echo "Common issues:"
    echo "- Authentication required: Use Personal Access Token or SSH key"
    echo "- Repository doesn't exist: Create it on GitHub first"
    echo "- Network issue: Check internet connection"
    exit 1
fi

# Push tags
echo ""
echo "→ Pushing tags..."
if git push origin v1.0-stable-platform; then
    echo "✅ Tag v1.0-stable-platform pushed successfully"
else
    echo "❌ Failed to push tag"
    exit 1
fi

# ====================================
# VERIFICATION
# ====================================

echo ""
echo "======================================"
echo "✅ SUCCESS! Repository pushed to GitHub"
echo "======================================"
echo ""
echo "📊 Summary:"
echo "  - Commit: $(git log --oneline -1)"
echo "  - Tag: v1.0-stable-platform"
echo "  - Files: $(git ls-files | wc -l)"
echo "  - Remote: $GITHUB_REPO_URL"
echo ""
echo "🔗 View your repository:"
echo "  ${GITHUB_REPO_URL%.git}"
echo ""
echo "📝 Next steps:"
echo "  1. Open the GitHub repository URL in your browser"
echo "  2. Verify all files are present (732 files expected)"
echo "  3. Check that tag 'v1.0-stable-platform' appears"
echo "  4. Review README.md for platform documentation"
echo ""
echo "🔄 To restore this version later:"
echo "  git checkout v1.0-stable-platform"
echo ""
