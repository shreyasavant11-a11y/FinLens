
const mongoose = require("mongoose");

const holdingSchema = new mongoose.Schema(
  {
    symbol: {
      type: String,
      required: true,
      trim: true,
      uppercase: true,
    },
    quantity: {
      type: Number,
      required: true,
      min: 0.000001,
    },
  },
  { _id: false }
);

const portfolioSchema = new mongoose.Schema(
  {
    name: {
      type: String,
      required: true,
      trim: true,
      maxlength: 100,
    },
    holdings: {
      type: [holdingSchema],
      required: true,
      validate: {
        validator: (holdings) => holdings.length > 0,
        message: "At least one holding is required",
      },
    },
    investment_amount: {
      type: Number,
      required: true,
      min: 1,
    },
    risk_preference: {
      type: String,
      enum: ["low", "moderate", "high"],
      default: "moderate",
    },
    period: {
      type: String,
      enum: ["1y", "2y", "5y"],
      default: "1y",
    },
    benchmark: {
      type: String,
      default: "^NSEI",
    },
  },
  { timestamps: true }
);

module.exports = mongoose.model("Portfolio", portfolioSchema);
