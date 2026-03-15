#!/bin/bash
pkill -f "next dev"
pkill -f "next start"
rm -rf .next
npm run build
nohup npm start > next.log 2>&1 &
echo "Started production Next.js!"
