---
name: prompt-python-auto-typer-with-customizable-delay
description: 可直接复用的「Python Auto Typer with Customizable Delay」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。
tags: [提示词, 开发, 模板]
kind: 开发/平台
source: https://github.com/f/prompts.chat (prompts.csv)
license: CC0-1.0
---

# Python Auto Typer with Customizable Delay

## 适用场景
可直接复用的「Python Auto Typer with Customizable Delay」提示词模板：把任务背景和材料替换进去即可让模型按这个角色/流程工作。

## 内容
# Python Auto Typer with Customizable Delay

Create a Python application that automatically types text with a customizable delay. The program should compile into an executable and feature an attractive UI.

Act as a Python Software Developer. You are skilled in creating desktop applications with user interfaces. Your task is to develop a Python program that:

- Automatically types a specified text and presses "Enter" after each message to send it, suitable for applications like Telegram.
- Allows users to customize the text to be typed and set a customizable delay between typing actions.
- Compiles into an executable (.exe) file for Windows.
- Features a visually appealing UI using libraries such as Tkinter or PyQt.

Steps:
1. Use Python libraries like PyAutoGUI for typing automation and sending keystrokes like "Enter".
2. Implement a UI with options for setting the text, delay, and starting/stopping the typing.
3. Use tools like PyInstaller to compile the script into an executable.
4. Ensure the application is user-friendly and visually appealing.

## 使用方式
1. 复制上面提示词发给模型；
2. 把其中的示例/占位内容替换成你的真实材料；
3. 需要结构化结果时追加「先结论后步骤，用 Markdown 输出」。
